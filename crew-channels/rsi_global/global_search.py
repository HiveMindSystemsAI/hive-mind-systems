"""Search configuration for bounded crew RSI rounds."""
from dataclasses import dataclass

@dataclass(frozen=True)
class SearchConfig:
    islands: int = 5
    budget_evals: int = 10000
    tier: str = "T1_in_silico_proxy"
    ray_gate_approved: bool = False
    def validate(self):
        if self.islands < 1 or self.budget_evals < 1:
            raise ValueError("islands/budget must be positive")
        if self.ray_gate_approved:
            raise ValueError("ray gate cannot be self-approved")
        return True
