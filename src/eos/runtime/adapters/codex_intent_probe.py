"""Cache-only metadata transport with a predeclared private intent projection."""
from .codex_recognition_probe import CodexRecognitionProbe
from .codex_predeclared_intent import PredeclaredIntent, match_intent, refusal


class CodexIntentProbe(CodexRecognitionProbe):
    refresh_workspace_metadata = False

    def __init__(self, declaration):
        if type(declaration) is not PredeclaredIntent:
            raise refusal('independent-prior-knowledge-not-acknowledged')
        declaration.validate()
        super().__init__()
        self.declaration = declaration
        self.intent_failure = None

    def _project(self, before, sessions, after, profile_id):
        try:
            return match_intent(before, sessions, after, profile_id, self.declaration)
        except Exception as exc:
            self.intent_failure = getattr(exc, 'intent_reason', 'metadata-unavailable')
            raise

    def observe(self, *args, **kwargs):
        self.declaration.validate()  # Refuse before any child, including direct use.
        return super().observe(*args, **kwargs)

    def discard_recognition(self):
        super().discard_recognition()
        self.declaration.discard()
