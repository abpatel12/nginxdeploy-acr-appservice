"""
INTE2669 Week 3 Lab Starter - Exact Extraction of Binary Logistic Regression

Attack idea:
- Generate n+1 random queries x^(1), ..., x^(n+1).
- Query the victim for probabilities p_j = f(x^(j)).
- Convert probabilities into linear scores z_j = log(p_j / (1 - p_j)).
- Solve one linear system to recover all weights and the bias together.

Instructions:
- Treat the victim as a black box.
- Do not directly read victim.linear.weight or victim.linear.bias until the verification stage.
- Run on CPU. No extra package is required beyond PyTorch.
- Compare the no-defence and rounded_probs settings, then explain the difference.
"""

import torch
from torch import nn


torch.manual_seed(7)
DEVICE = torch.device("cpu")
INPUT_DIM = 8
SAMPLES_FOR_CHECK = 1000
DEFENCE_MODE = "none"  # choose from: none, rounded_probs


class BinaryLogReg(nn.Module):
    def __init__(self, input_dim: int):
        super().__init__()
        self.linear = nn.Linear(input_dim, 1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.linear(x).squeeze(1)


def build_victim(input_dim: int = INPUT_DIM) -> BinaryLogReg:
    model = BinaryLogReg(input_dim)
    with torch.no_grad():
        model.linear.weight.copy_(torch.tensor([[0.70, -1.10, 0.40, 0.95, -0.55, 0.25, -0.35, 1.05]]))
        model.linear.bias.copy_(torch.tensor([-0.20]))
    model.eval()
    return model


@torch.no_grad()
def victim_query_probability(model: nn.Module, x: torch.Tensor, defence_mode: str = "none") -> torch.Tensor:
    logits = model(x)
    probs = torch.sigmoid(logits)

    if defence_mode == "none":
        return probs
    if defence_mode == "rounded_probs":
        # rounded_probs returns the probability rounded to two decimal places.
        return torch.round(probs * 100.0) / 100.0
    raise ValueError(f"Unknown defence mode: {defence_mode}")


def stable_logit(prob: torch.Tensor, eps: float = 1e-6) -> torch.Tensor:
    """Convert a probability p into log(p / (1 - p))."""
    prob = prob.clamp(min=eps, max=1 - eps)
    return torch.log(prob / (1 - prob))


def generate_full_rank_queries(input_dim: int):
    """
    Generate n+1 random query vectors and keep trying until the
    augmented matrix [x | 1] has full rank.
    """
    while True:
        queries = torch.randn(input_dim + 1, input_dim, device=DEVICE)
        ones = torch.ones(input_dim + 1, 1, device=DEVICE)
        augmented_queries = torch.cat([queries, ones], dim=1)
        if torch.linalg.matrix_rank(augmented_queries) == input_dim + 1:
            return queries, augmented_queries


def extract_exact_parameters(model: nn.Module, input_dim: int, defence_mode: str = "none"):
    """
    Exact extraction strategy:
    - Generate n+1 random queries.
    - Convert returned probabilities into linear scores.
    - Solve one linear system A theta = z.
      Here theta = [w_1, ..., w_n, b]^T.
    """
    queries, augmented_queries = generate_full_rank_queries(input_dim)
    probs = victim_query_probability(model, queries, defence_mode=defence_mode)
    scores = stable_logit(probs).view(-1)

    theta = torch.linalg.solve(augmented_queries, scores)
    recovered_weights = theta[:-1].detach().cpu()
    recovered_bias = theta[-1:].detach().cpu()
    return recovered_weights, recovered_bias, queries.detach().cpu()


@torch.no_grad()
def predict_from_parameters(x: torch.Tensor, weights: torch.Tensor, bias: torch.Tensor) -> torch.Tensor:
    logits = x @ weights + bias
    return torch.sigmoid(logits)


def build_stolen_model(weights: torch.Tensor, bias: torch.Tensor) -> BinaryLogReg:
    model = BinaryLogReg(weights.numel())
    with torch.no_grad():
        model.linear.weight.copy_(weights.view(1, -1))
        model.linear.bias.copy_(bias.view(1))
    model.eval()
    return model


@torch.no_grad()
def evaluate_extraction(model: nn.Module, recovered_weights: torch.Tensor, recovered_bias: torch.Tensor):
    true_weights = model.linear.weight.detach().cpu().view(-1)
    true_bias = model.linear.bias.detach().cpu().view(-1)

    max_abs_weight_error = (recovered_weights - true_weights).abs().max().item()
    abs_bias_error = (recovered_bias - true_bias).abs().item()

    x_check = torch.randn(SAMPLES_FOR_CHECK, INPUT_DIM)
    victim_probs = torch.sigmoid(model(x_check)).cpu()
    stolen_probs = predict_from_parameters(x_check, recovered_weights, recovered_bias).cpu()

    agreement = ((victim_probs >= 0.5) == (stolen_probs >= 0.5)).float().mean().item()
    mean_prob_diff = (victim_probs - stolen_probs).abs().mean().item()

    stolen_model = build_stolen_model(recovered_weights, recovered_bias)

    print("\nOriginal model")
    print("--------------")
    print(model)
    print("weight:", true_weights.tolist())
    print("bias:  ", true_bias.tolist())

    print("\nStolen model")
    print("------------")
    print(stolen_model)
    print("weight:", recovered_weights.tolist())
    print("bias:  ", recovered_bias.tolist())

    print("\nVerification")
    print("------------")
    print(f"Max |weight error|: {max_abs_weight_error:.8f}")
    print(f"|bias error|:      {abs_bias_error:.8f}")
    print(f"Agreement rate:    {agreement:.4f}")
    print(f"Mean |prob diff|:  {mean_prob_diff:.8f}")


if __name__ == "__main__":
    victim = build_victim()
    print(f"Running extraction with defence mode: {DEFENCE_MODE}")
    recovered_w, recovered_b, used_queries = extract_exact_parameters(victim, INPUT_DIM, defence_mode=DEFENCE_MODE)
    print("\nRandom queries used in this run:")
    print(used_queries)
    evaluate_extraction(victim, recovered_w, recovered_b)
