"""
INTE2669 Week 3 Lab Starter - Query-Based Model Stealing of a Fashion-MNIST MLP

This script tries to load a Fashion-MNIST victim model from fashion_mnist_mlp.pth.
If the checkpoint is missing, it will train a small Fashion-MNIST fallback victim.

In this lab:
- The victim API always returns a probability vector.
- There is no label-only mode.
- The model-stealing loss is already provided to you.
- You only need to complete TODO 1 and TODO 2, each with one short line.
"""

from pathlib import Path

import torch
import torch.nn.functional as F
from torch import nn
from torch.utils.data import DataLoader, Subset
from torchvision import datasets, transforms


PREFER_GPU = False  # keep False for the default CPU path
DATA_DIR = "data"
VICTIM_PATH = "fashion_mnist_mlp.pth"
FALLBACK_VICTIM_PATH = "week3_fashion_fallback_victim.pth"
BATCH_SIZE = 64
VICTIM_TRAIN_EPOCHS = 2
SURROGATE_EPOCHS = 3
QUERY_SET_SIZE = 3000
VICTIM_TRAIN_SIZE = 10000
TRANSFER_SUBSET_OFFSET = 10000
DEFENCE_MODE = "none"  # choose from: none, rounded_probs


def get_device() -> torch.device:
    if PREFER_GPU and torch.cuda.is_available():
        return torch.device("cuda")
    return torch.device("cpu")


DEVICE = get_device()


class SimpleMLP(nn.Module):
    def __init__(self):
        super().__init__()
        self.network = nn.Sequential(
            nn.Flatten(),
            nn.Linear(28 * 28, 128),
            nn.ReLU(),
            nn.Linear(128, 10),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.network(x)


def load_fashion_mnist():
    transform = transforms.ToTensor()
    train_dataset = datasets.FashionMNIST(root=DATA_DIR, train=True, download=True, transform=transform)
    test_dataset = datasets.FashionMNIST(root=DATA_DIR, train=False, download=True, transform=transform)
    return train_dataset, test_dataset


def make_loader(dataset, batch_size=BATCH_SIZE, shuffle=False):
    return DataLoader(dataset, batch_size=batch_size, shuffle=shuffle)


@torch.no_grad()
def evaluate_accuracy(model: nn.Module, dataloader: DataLoader, device: torch.device) -> float:
    model.eval()
    total = 0
    correct = 0
    for images, labels in dataloader:
        images = images.to(device)
        labels = labels.to(device)
        logits = model(images)
        predictions = logits.argmax(dim=1)
        correct += (predictions == labels).sum().item()
        total += labels.size(0)
    return correct / total


@torch.no_grad()
def agreement_rate(victim: nn.Module, surrogate: nn.Module, dataloader: DataLoader, device: torch.device) -> float:
    victim.eval()
    surrogate.eval()
    total = 0
    agree = 0
    for images, _ in dataloader:
        images = images.to(device)
        victim_labels = victim(images).argmax(dim=1)
        surrogate_labels = surrogate(images).argmax(dim=1)
        agree += (victim_labels == surrogate_labels).sum().item()
        total += images.size(0)
    return agree / total


def train_classifier(model: nn.Module, dataloader: DataLoader, epochs: int, device: torch.device):
    optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)
    loss_fn = nn.CrossEntropyLoss()

    for epoch in range(epochs):
        model.train()
        running_loss = 0.0
        total = 0
        correct = 0

        for images, labels in dataloader:
            images = images.to(device)
            labels = labels.to(device)

            logits = model(images)
            loss = loss_fn(logits, labels)

            optimizer.zero_grad()
            loss.backward()
            optimizer.step()

            running_loss += loss.item() * labels.size(0)
            correct += (logits.argmax(dim=1) == labels).sum().item()
            total += labels.size(0)

        print(
            f"Victim epoch {epoch + 1}/{epochs} | "
            f"loss={running_loss / total:.4f} | acc={correct / total:.4f}"
        )


def load_or_train_victim(train_dataset, device: torch.device) -> nn.Module:
    victim = SimpleMLP().to(device)

    if Path(VICTIM_PATH).exists():
        victim.load_state_dict(torch.load(VICTIM_PATH, map_location=device))
        victim.eval()
        print(f"Loaded Fashion-MNIST victim from: {VICTIM_PATH}")
        return victim

    if Path(FALLBACK_VICTIM_PATH).exists():
        victim.load_state_dict(torch.load(FALLBACK_VICTIM_PATH, map_location=device))
        victim.eval()
        print(f"Loaded fallback victim from: {FALLBACK_VICTIM_PATH}")
        return victim

    print("No Week 2 Fashion-MNIST checkpoint found. Training a fallback victim on a subset.")
    train_subset = Subset(train_dataset, list(range(VICTIM_TRAIN_SIZE)))
    train_loader = make_loader(train_subset, shuffle=True)
    train_classifier(victim, train_loader, epochs=VICTIM_TRAIN_EPOCHS, device=device)
    torch.save(victim.state_dict(), FALLBACK_VICTIM_PATH)
    print(f"Saved fallback victim to: {FALLBACK_VICTIM_PATH}")
    victim.eval()
    return victim


@torch.no_grad()
def victim_api(victim: nn.Module, images: torch.Tensor, defence_mode: str = "none") -> torch.Tensor:
    probs = F.softmax(victim(images), dim=1)

    if defence_mode == "none":
        return probs
    elif defence_mode == "rounded_probs":
        # rounded_probs rounds each class probability to one decimal place.
        # The vector is then renormalised so that the values still sum to 1.
        rounded = torch.round(probs * 10.0) / 10.0
        rounded = rounded / rounded.sum(dim=1, keepdim=True).clamp_min(1e-6)
        return rounded
    else:
        raise ValueError(f"Unknown defence mode: {defence_mode}")


def stealing_loss(student_logits: torch.Tensor, soft_targets: torch.Tensor) -> torch.Tensor:
    """
    Model-stealing loss:
    - convert student logits into log-probabilities with log_softmax
    - compare them with the victim targets using KL divergence
    """
    student_log_probs = F.log_softmax(student_logits, dim=1)
    return F.kl_div(student_log_probs, soft_targets.clamp_min(1e-8), reduction="batchmean")


def train_surrogate(victim: nn.Module, surrogate: nn.Module, query_loader: DataLoader, epochs: int, device: torch.device):
    optimizer = torch.optim.Adam(surrogate.parameters(), lr=1e-3)

    for epoch in range(epochs):
        surrogate.train()
        running_loss = 0.0
        total = 0

        for images, _ in query_loader:
            images = images.to(device)

            with torch.no_grad():
                victim_outputs = victim_api(victim, images, defence_mode=DEFENCE_MODE)

            # TODO 1:
            # Fill one line only. Use the queried victim outputs as the training target.
            soft_targets = None  # TODO 1: replace

            student_logits = surrogate(images)

            # TODO 2:
            # Fill one line only. Compute the model-stealing loss.
            loss = None  # TODO 2: replace

            optimizer.zero_grad()
            loss.backward()
            optimizer.step()

            running_loss += loss.item() * images.size(0)
            total += images.size(0)

        print(f"Surrogate epoch {epoch + 1}/{epochs} | loss={running_loss / total:.4f}")


def main():
    print(f"Using device: {DEVICE}")
    print(f"Defence mode: {DEFENCE_MODE}")

    train_dataset, test_dataset = load_fashion_mnist()

    victim = load_or_train_victim(train_dataset, DEVICE)
    surrogate = SimpleMLP().to(DEVICE)

    query_indices = list(range(TRANSFER_SUBSET_OFFSET, TRANSFER_SUBSET_OFFSET + QUERY_SET_SIZE))
    query_subset = Subset(train_dataset, query_indices)
    query_loader = make_loader(query_subset, shuffle=True)

    test_loader = make_loader(test_dataset, shuffle=False)

    train_surrogate(victim, surrogate, query_loader, epochs=SURROGATE_EPOCHS, device=DEVICE)

    victim_acc = evaluate_accuracy(victim, test_loader, DEVICE)
    surrogate_acc = evaluate_accuracy(surrogate, test_loader, DEVICE)
    agreement = agreement_rate(victim, surrogate, test_loader, DEVICE)

    print("\nFinal evaluation")
    print("----------------")
    print(f"Victim test accuracy:       {victim_acc:.4f}")
    print(f"Surrogate test accuracy:    {surrogate_acc:.4f}")
    print(f"Victim-surrogate agreement: {agreement:.4f}")


if __name__ == "__main__":
    main()
