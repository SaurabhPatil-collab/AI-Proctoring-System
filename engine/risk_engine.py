class RiskEngine:

    def __init__(self, decay_step=2):
        self.score = 0
        self.decay_step = decay_step

    def update_score(self, violation):
        weights = {
            "PHONE DETECTED": 50,
            "MULTIPLE PERSON DETECTED": 60,
            "LOOKING LEFT": 10,
            "LOOKING RIGHT": 10,
            "NO FACE": 20,
            "TAB SWITCH": 25,
            "WINDOW BLUR": 15,
            "MULTIPLE TAB SWITCHES": 35,
            "IDLE ACTIVITY": 10,
        }

        self.score += weights.get(violation, 0)
        self.score = min(self.score, 100)

    def cool_down(self):
        self.score = max(0, self.score - self.decay_step)

    def get_score(self):
        return self.score

    def get_level(self):

        if self.score >= 90:
            return "TERMINATE"

        elif self.score >= 60:
            return "FLAGGED"

        elif self.score >= 30:
            return "WARNING"

        else:
            return "SAFE"
