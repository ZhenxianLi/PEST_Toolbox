"""PsychoPy Builder loop for the PEST staircase."""

from psychopy.experiment.loops import StairHandler
from psychopy.experiment.params import Param
from psychopy.localization import _translate

__all__ = ["PestHandler"]


class PestHandler(StairHandler):
    """PEST staircase in the "Add loop" menu of the Builder.

    This is the Builder side of :class:`psychopy_pest.PestHandler`: it holds
    the parameters shown in the loop dialog and writes the Python code that
    creates the handler.

    ``type`` stays ``'StairHandler'``, as set by the parent class, because
    Components compare it with that name to decide whether to send their
    response to the loop.
    """

    # Studio saves the tag to the .psyexp file and PsychoPy saves the class
    # name, so the two have to be the same.
    tag = "PestHandler"
    label = "PEST staircase"
    plugin = "psychopy-pest"

    def __init__(self, exp, name="stair", startVal='', startStepSize=8,
                 minStepSize=1, maxStepSize=32, decisionRule='wald',
                 pThreshold=0.75, waldLimit=1, nDown=2, nUp=1, maxTrials='',
                 minVal='', maxVal='', isTrials=True):
        super().__init__(exp, name=name, startVal=startVal, nUp=nUp,
                         nDown=nDown, minVal=minVal, maxVal=maxVal,
                         isTrials=isTrials)
        # PEST has its own rules for the step size and the end of the run
        for key in ("nReps", "step sizes", "step type", "N reversals"):
            del self.params[key]
        self.order = [
            "name",
            "isTrials",
            "start value",
            "start step size",
            "min step size",
            "max step size",
            "decision rule",
            "p threshold",
            "Wald limit",
            "N down",
            "N up",
            "max trials",
            "max value",
            "min value",
        ]

        self.params['start value'].hint = _translate(
            "The level of the first trial. A correct response makes the level "
            "go down, so lower values should be harder")
        self.params['max value'].hint = _translate(
            "The maximum value the level can take. Leave blank for no limit")
        self.params['min value'].hint = _translate(
            "The minimum value the level can take. Leave blank for no limit")
        self.params['N down'].hint = _translate(
            "The number of consecutive correct answers before the level goes "
            "down")
        self.params['N up'].hint = _translate(
            "The number of consecutive incorrect answers before the level "
            "goes up")

        self.params['start step size'] = Param(
            startStepSize, valType='code', inputType='single',
            categ="Staircase",
            label=_translate('Start step size'),
            hint=_translate("The size of the first step, in the same unit as "
                            "the start value"))
        self.params['min step size'] = Param(
            minStepSize, valType='code', inputType='single',
            categ="Staircase",
            label=_translate('Min step size'),
            hint=_translate("The staircase ends when a reversal would halve "
                            "the step below this size"))
        self.params['max step size'] = Param(
            maxStepSize, valType='code', inputType='single',
            categ="Staircase",
            label=_translate('Max step size'),
            hint=_translate("The largest size a step can grow to"))
        self.params['decision rule'] = Param(
            decisionRule, valType='str', inputType='choice',
            categ="Staircase",
            allowedVals=['wald', 'updown'],
            allowedLabels=[_translate('Wald sequential test'),
                           _translate('N-down/M-up')],
            label=_translate('Decision rule'),
            hint=_translate("How to decide when the level changes: the "
                            "sequential test of the original PEST, or a fixed "
                            "number of consecutive answers"))
        self.params['p threshold'] = Param(
            pThreshold, valType='code', inputType='single',
            categ="Staircase",
            label=_translate('P threshold'),
            hint=_translate("The proportion of correct answers at the "
                            "threshold, e.g. 0.75"))
        self.params['Wald limit'] = Param(
            waldLimit, valType='code', inputType='single',
            categ="Staircase",
            label=_translate('Wald limit'),
            hint=_translate("How far the number of correct answers may "
                            "deviate from the expected number before the "
                            "level changes. Larger is slower but more "
                            "reliable"))
        self.params['max trials'] = Param(
            maxTrials, valType='code', inputType='single',
            categ="Staircase",
            label=_translate('Max trials'),
            hint=_translate("End the staircase after this many trials even "
                            "if PEST has not finished. Leave blank for no "
                            "limit"))

        # show only the parameters of the chosen decision rule
        self.depends = [
            {
                "dependsOn": "decision rule",
                "condition": f"=='{rule}'",
                "param": param,
                "true": "show",
                "false": "hide",
            }
            for rule, param in (("wald", "p threshold"),
                                ("wald", "Wald limit"),
                                ("updown", "N down"),
                                ("updown", "N up"))
        ]

    def writeLoopStartCode(self, buff):
        # also a 'thisName' for use in "for thisTrial in trials:"
        self.thisName = self.exp.namespace.makeLoopIndex(self.name)
        # limits which are left blank mean no limit
        params = {key: str(param) for key, param in self.params.items()}
        for key in ("max trials", "max value", "min value"):
            params[key] = params[key].strip() or "None"

        code = (
            "\n"
            "# --- Prepare to start PEST staircase '%(name)s' --- \n"
            "# set up handler to look after next chosen value etc\n"
            "%(name)s = data.PestHandler(\n"
            "    startVal=%(start value)s, \n"
            "    extraInfo=expInfo,\n"
            "    startStepSize=%(start step size)s, \n"
            "    minStepSize=%(min step size)s, \n"
            "    maxStepSize=%(max step size)s, \n"
            "    decisionRule=%(decision rule)s, \n"
            "    pThreshold=%(p threshold)s, \n"
            "    waldLimit=%(Wald limit)s, \n"
            "    nDown=%(N down)s,\n"
            "    nUp=%(N up)s, \n"
            "    maxTrials=%(max trials)s, \n"
            "    minVal=%(min value)s, \n"
            "    maxVal=%(max value)s,\n"
            "    originPath=-1, \n"
            "    name='%(name)s',\n"
            "    isTrials=%(isTrials)s, \n"
            ")\n"
            "thisExp.addLoop(%(name)s)  # add the loop to the experiment\n"
            "level = {thisName} = %(start value)s  # initialise some vals\n"
            "\n"
            "for {thisName} in %(name)s:\n"
        ).replace("{thisName}", self.thisName)
        buff.writeIndentedLines(code % params)
        buff.setIndentLevel(1, relative=True)
        code = (
            "currentLoop = %(name)s\n"
            "thisExp.timestampOnFlip(win, 'thisRow.t', format=globalClock.format)\n"
            "level = {thisName}\n"
        ).replace("{thisName}", self.thisName)
        buff.writeIndentedLines(code % params)
