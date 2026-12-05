"""A small PPO: the physics runs on the AMD GPU, the networks on the CPU with PyTorch."""

import torch
from torch import nn


def mlp(inputs, outputs):
    return nn.Sequential(nn.Linear(inputs, 256), nn.ELU(), nn.Linear(256, 128), nn.ELU(),
                         nn.Linear(128, 128), nn.ELU(), nn.Linear(128, outputs))


class Policy(nn.Module):
    def __init__(self, obs_dim, act_dim):
        super().__init__()
        self.actor, self.critic = mlp(obs_dim, act_dim), mlp(obs_dim, 1)
        with torch.no_grad():
            self.actor[-1].weight *= 0.05
            self.actor[-1].bias *= 0
        self.log_std = nn.Parameter(torch.full((act_dim,), -0.5))
        self.register_buffer("mean", torch.zeros(obs_dim))
        self.register_buffer("var", torch.ones(obs_dim))
        self.register_buffer("count", torch.tensor(1e-4, dtype=torch.float64))

    def update_statistics(self, obs):
        n = obs.shape[0]
        total = self.count + n
        delta = obs.mean(0) - self.mean
        self.var.copy_((self.var * self.count + obs.var(0) * n + delta**2 * self.count * n / total) / total)
        self.mean += delta * (n / total).float()
        self.count.copy_(total)

    def normalize(self, obs):
        return torch.clamp((obs - self.mean) / torch.sqrt(self.var + 1e-2), -5, 5)

    def forward(self, obs):
        x = self.normalize(obs)
        mean = self.actor(x)
        return torch.distributions.Normal(mean, self.log_std.exp()), self.critic(x).squeeze(-1)


def update(policy, optimizer, batch, epochs=5, minibatches=8, clip=0.2, entropy=0.004, target_kl=0.01):
    obs, act, old_logp, adv, ret, old_mean, old_std = batch
    adv = (adv - adv.mean()) / (adv.std() + 1e-6)
    size = len(obs) // minibatches
    kls = []
    for _ in range(epochs):
        for idx in torch.randperm(len(obs)).split(size):
            dist, value = policy(obs[idx])
            ratio = torch.exp(dist.log_prob(act[idx]).sum(-1) - old_logp[idx])
            actor = -torch.min(ratio * adv[idx], torch.clamp(ratio, 1 - clip, 1 + clip) * adv[idx]).mean()
            critic = ((value - ret[idx]) ** 2).mean()
            bound = (torch.relu(dist.mean.abs() - 1.2) ** 2).sum(-1).mean()
            loss = actor + 0.5 * critic - entropy * dist.entropy().sum(-1).mean() + 0.1 * bound
            optimizer.zero_grad()
            loss.backward()
            nn.utils.clip_grad_norm_(policy.parameters(), 1.0)
            optimizer.step()
            with torch.no_grad():  # learning rate follows the change of the policy
                old = torch.distributions.Normal(old_mean[idx], old_std)
                kl = torch.distributions.kl_divergence(old, dist).sum(-1).mean().item()
                policy.log_std.clamp_(-1.8, 0.0)
            kls.append(kl)
            for g in optimizer.param_groups:
                if kl > 2 * target_kl:
                    g["lr"] = max(g["lr"] / 1.3, 5e-5)
                elif kl < 0.5 * target_kl:
                    g["lr"] = min(g["lr"] * 1.3, 2e-3)
    return sum(kls) / len(kls)
