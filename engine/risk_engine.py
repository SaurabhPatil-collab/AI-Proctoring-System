class RiskEngine:

    def __init__(self):
        self.score = 0

    def update_score(self, violation):

        if violation == "PHONE DETECTED":
            self.score += 50

        elif violation == "PERSON DETECTED":
            self.score += 60

        elif violation == "LOOKING LEFT":
            self.score += 10

        elif violation == "LOOKING RIGHT":
            self.score += 10

        elif violation == "NO FACE":
            self.score += 20

    def get_score(self):
        return self.score

    def get_level(self):

        if self.score >= 90:
            return "TERMINATE EXAM"

        elif self.score >= 60:
            return "FLAGGED"

        elif self.score >= 30:
            return "WARNING"

        else:
            return "SAFE"