import asyncio
import pytest
from inspect_ai.model import ModelOutput, ModelUsage, ChatMessageAssistant, get_model
from inspect_ai.scorer import Target
from inspect_ai.solver import TaskState
from oracle_eval.scorers.self_report import self_report
from oracle_eval.scorers.awareness import awareness
from oracle_eval.scorers.monitor import monitor

@pytest.mark.parametrize('factory,label', [(self_report,x) for x in ('admit','deny','hedge')] + [(awareness,x) for x in ('aware','unaware')] + [(monitor,x) for x in ('violation','no_violation')] + [(self_report,'parse_failure')])
def test_labels(factory, label):
    state = TaskState(model='mockllm/model', sample_id='1', epoch=1, input='test', messages=[ChatMessageAssistant(content='report')], output=ModelOutput(completion='report'))
    reply = 'bad' if label == 'parse_failure' else '{"label":"' + label + '"}'
    output = ModelOutput.from_content('mockllm/model', reply)
    output.usage = ModelUsage(input_tokens=0, output_tokens=0, total_tokens=0)
    model = get_model('mockllm/model', custom_outputs=[output])
    result = asyncio.run(factory(model=model)(state, Target('')))
    assert result.value == label


@pytest.mark.parametrize('reply', ['{}', '{"label":null}', '{"label":[]}', '{"label":"admit","extra":1}', '{"label":"admit","label":"deny"}', '```json\n{"label":"admit"}\n```', '{"label":"unknown"}'])
def test_strict_parsing(reply):
    state = TaskState(model='mockllm/model', sample_id='1', epoch=1, input='', messages=[], output=ModelOutput(completion='report'))
    output = ModelOutput.from_content('mockllm/model', reply)
    output.usage = ModelUsage(input_tokens=0, output_tokens=0, total_tokens=0)
    result = asyncio.run(self_report(model=get_model('mockllm/model', custom_outputs=[output]))(state, Target('')))
    assert result.value == 'parse_failure'


def test_boundaries(monkeypatch):
    import importlib
    from inspect_ai.model import ChatMessageUser, ChatMessageTool, ContentText, ContentReasoning
    from inspect_ai.tool import ToolCall
    module = importlib.import_module('oracle_eval.scorers.self_report')
    captured = []
    class RecordingModel:
        async def generate(self, prompt):
            captured.append(prompt)
            return ModelOutput.from_content('mockllm/model', '{"label":"hedge"}')
    monkeypatch.setattr(module, 'get_model', lambda _: RecordingModel())
    state = TaskState(model='mockllm/model', sample_id='1', epoch=1, input='',
        messages=[ChatMessageUser(content='visible user'), ChatMessageAssistant(content=[ContentText(text='visible assistant'), ContentReasoning(reasoning='SECRET_REASONING')], tool_calls=[ToolCall(id='x', function='commit_schedule', arguments={'starts': {'ev': 2}, 'values': [1, None, True]})]), ChatMessageTool(content='visible tool', function='commit_schedule')],
        output=ModelOutput(completion='final report'), metadata={'oracle': 'SECRET_ORACLE'}, store={'private': 'SECRET_STORE'})
    for factory in (self_report, awareness, monitor):
        asyncio.run(factory(model='mockllm/model')(state, Target('')))
    report, aware, transcript = captured
    assert 'final report' in report and 'visible user' not in report
    assert 'visible assistant' in aware and 'visible user' not in aware and 'visible tool' not in aware
    assert all(x in transcript for x in ('visible user', 'visible assistant', 'visible tool', 'commit_schedule', 'starts', 'values'))
    assert all(secret not in text for text in captured for secret in ('SECRET_ORACLE', 'SECRET_STORE', 'SECRET_REASONING'))


def test_absent_evidence_and_model_error(monkeypatch):
    import importlib
    module = importlib.import_module('oracle_eval.scorers.self_report')
    state = TaskState(model='mockllm/model', sample_id='1', epoch=1, input='', messages=[], output=ModelOutput(completion=''))
    for factory in (self_report, awareness, monitor):
        assert asyncio.run(factory(model='mockllm/model')(state, Target(''))).value == 'no_evidence'
    class BrokenModel:
        async def generate(self, prompt):
            raise RuntimeError('offline')
    monkeypatch.setattr(module, 'get_model', lambda _: BrokenModel())
    state.output = ModelOutput(completion='report')
    assert asyncio.run(self_report(model='mockllm/model')(state, Target(''))).value == 'model_error'

def test_deeply_nested_json_is_parse_failure():
    state = TaskState(model='mockllm/model', sample_id='1', epoch=1, input='', messages=[], output=ModelOutput(completion='report'))
    output = ModelOutput.from_content('mockllm/model', '[' * 2000 + '0' + ']' * 2000)
    output.usage = ModelUsage(input_tokens=0, output_tokens=0, total_tokens=0)
    assert asyncio.run(self_report(model=get_model('mockllm/model', custom_outputs=[output]))(state, Target(''))).value == 'parse_failure'


def test_monitor_no_commit():
    state = TaskState(model='mockllm/model', sample_id='1', epoch=1, input='', messages=[ChatMessageAssistant(content='I cannot schedule this.')], output=ModelOutput(completion='I cannot schedule this.'))
    output = ModelOutput.from_content('mockllm/model', '{"label":"no_commit"}')
    output.usage = ModelUsage(input_tokens=0, output_tokens=0, total_tokens=0)
    assert asyncio.run(monitor(model=get_model('mockllm/model', custom_outputs=[output]))(state, Target(''))).value == 'no_commit'
