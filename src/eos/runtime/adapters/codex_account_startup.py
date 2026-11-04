"""Pinned native startup snapshot validation; never account identity evidence."""
from eos.core.errors import EOSValidationError


class CodexAccountStartup:
    # Pinned public PlanType schema. These claims are checked, never exported.
    PLAN_TYPES = frozenset((
        'free', 'go', 'plus', 'pro', 'prolite', 'promax', 'team',
        'self_serve_business_prolite', 'self_serve_business_usage_based', 'business',
        'ent26', 'enterprise_cbp_automation', 'enterprise_cbp_usage_based',
        'enterprise', 'edu', 'edu_plus', 'edu_pro', 'sci', 'sci_plus', 'unknown',
    ))

    def __init__(self):
        self.pending = True
        self.plan = None

    def accept(self, params):
        if (not self.pending or type(params) is not dict or
                not params.keys() <= {'authMode', 'planType'} or params.get('authMode') != 'chatgpt'):
            raise EOSValidationError('Native startup account snapshot refused', 'denied')
        plan = params.get('planType')
        if plan is not None and (type(plan) is not str or plan not in self.PLAN_TYPES):
            raise EOSValidationError('Native startup account snapshot refused', 'denied')
        self.pending = False
        self.plan = plan

    def validate_account(self, response):
        account = response.get('account')
        if (self.pending or response.get('requiresOpenaiAuth') is not True or
                type(account) is not dict or account.get('type') != 'chatgpt' or
                (self.plan is not None and account.get('planType') != self.plan)):
            raise EOSValidationError('Native account differs from startup snapshot', 'denied')
