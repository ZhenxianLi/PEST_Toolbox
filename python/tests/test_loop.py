"""Tests for the Builder loop; skipped when PsychoPy is not installed."""

import types

import pytest

pytest.importorskip("psychopy.data")

from psychopy import data, experiment, plugins  # noqa: E402
from psychopy.experiment import exports, loops  # noqa: E402
from psychopy.experiment.routines import Routine  # noqa: E402

import psychopy_pest  # noqa: E402
from psychopy_pest.loops import PestHandler  # noqa: E402


@pytest.fixture(autouse=True)
def plugin():
    plugins.scanPlugins()
    assert plugins.loadPlugin("psychopy-pest")


def make_experiment(**kwargs):
    """An experiment with one Routine, looped over by PEST."""
    exp = experiment.Experiment()
    routine = Routine(name="trial", exp=exp)
    exp.addRoutine("trial", routine)
    keyboard = experiment.getAllComponents()["KeyboardComponent"](
        exp, "trial", name="resp", storeCorrect=True, correctAns="space")
    routine.append(keyboard)
    exp.flow.addRoutine(routine, 0)
    loop = PestHandler(exp, name="stair", **{"startVal": "20", **kwargs})
    exp.flow.addLoop(loop, 0, 1)
    return exp


def run_loop(loop, respond):
    """Run the code the loop writes, answering each trial with respond()."""
    buff = exports.IndentingBuffer(target="PsychoPy")
    loop.writeLoopStartCode(buff)
    buff.writeIndentedLines(f"{loop.name}.addResponse(respond(level), level)\n")
    loop.writeLoopEndCode(buff)
    this_exp = data.ExperimentHandler(savePickle=False, saveWideText=False)
    this_exp.timestampOnFlip = lambda *args, **kwargs: None
    namespace = dict(
        data=data, thisExp=this_exp, expInfo={}, win=None, thisSession=None,
        globalClock=types.SimpleNamespace(format=float), respond=respond)
    exec(buff.getvalue(), namespace)
    return namespace[loop.name], this_exp


def test_plugin_registers_loop_in_builder():
    assert loops.PestHandler is PestHandler
    assert loops.getAllLoopTypes()["PestHandler"] is PestHandler
    # builtin loops are still there
    assert loops.getAllLoopTypes()["StairHandler"] is loops.StairHandler


def test_tag_matches_class_name():
    # .psyexp files hold one or the other, depending on what saved them
    assert PestHandler.tag == PestHandler.__name__


def test_dialog_shows_the_parameters_of_the_chosen_rule():
    params = experiment.getLoopProfiles()["PestHandler"]["params"]
    assert list(params) == PestHandler(experiment.Experiment()).order
    shown = {name: param["depends"]["shown"]
             for name, param in params.items() if param["depends"]["shown"]}
    wald = [{"param": "decision rule", "condition": "=='wald'"}]
    updown = [{"param": "decision rule", "condition": "=='updown'"}]
    assert shown == {"p threshold": wald, "Wald limit": wald,
                     "N down": updown, "N up": updown}


def test_defaults_match_the_handler():
    exp = experiment.Experiment()
    handler, _ = run_loop(PestHandler(exp, startVal="20"), lambda level: level > 10)
    default = psychopy_pest.PestHandler(startVal=20, autoLog=False)
    for name in ("minStepSize", "maxStepSize", "decisionRule", "pThreshold",
                 "waldLimit", "nDown", "nUp", "maxTrials", "minVal", "maxVal",
                 "stepSizes"):
        assert getattr(handler, name) == getattr(default, name), name


def test_written_code_runs_the_staircase():
    loop = PestHandler(experiment.Experiment(), startVal="20", maxTrials="50",
                       minVal="-5", maxVal="$20 + 10", decisionRule="updown",
                       nDown="1", nUp="1")
    handler, this_exp = run_loop(loop, lambda level: level > 10)
    assert type(handler) is psychopy_pest.PestHandler
    assert handler.finished
    assert handler.threshold == pytest.approx(10, abs=2)
    assert (handler.minVal, handler.maxVal, handler.maxTrials) == (-5, 30, 50)
    # one row per trial, with the estimate in the last one
    rows = this_exp.getAllEntries()
    assert len(rows) == len(handler.data)
    assert [row.get("stair.threshold") for row in rows] == (
        [None] * (len(rows) - 1) + [handler.threshold])


def test_keyboard_sends_its_response_to_the_loop():
    script = make_experiment().writeScript(expPath="pest.psyexp")
    compile(script, "pest.py", "exec")
    assert "stair = data.PestHandler(" in script
    assert "stair.addResponse(resp.corr, level)" in script


def test_loop_survives_saving_and_loading(tmp_path):
    path = str(tmp_path / "pest.psyexp")
    make_experiment(startStepSize="4", decisionRule="updown").saveToXML(path)
    exp = experiment.Experiment()
    exp.loadFromXML(path)
    loop = exp.flow[0].loop
    assert type(loop) is PestHandler
    assert loop.params["start value"].val == "20"
    assert loop.params["start step size"].val == "4"
    assert loop.params["decision rule"].val == "updown"
    assert loop.params["max trials"].val == ""
