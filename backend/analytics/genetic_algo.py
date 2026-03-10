"""
Genetic Algorithm optimizer for backtesting strategy parameters.

Uses evolutionary computation to find optimal trading strategy
parameters (e.g., moving average periods, thresholds).
"""

from __future__ import annotations

import numpy as np


def optimize_strategy(
    close_prices: np.ndarray,
    pop_size: int = 50,
    n_generations: int = 30,
    crossover_prob: float = 0.7,
    mutation_prob: float = 0.2,
) -> tuple[list[float], float, list[dict]]:
    """
    Optimize SMA crossover strategy parameters using a genetic algorithm.

    Searches for optimal (fast_period, slow_period) that maximize Sharpe ratio.

    Args:
        close_prices: Array of closing prices.
        pop_size: Population size per generation.
        n_generations: Number of generations to evolve.
        crossover_prob: Probability of crossover.
        mutation_prob: Probability of mutation.

    Returns:
        (best_params, best_fitness, generation_log)
    """
    try:
        return _deap_optimize(close_prices, pop_size, n_generations, crossover_prob, mutation_prob)
    except ImportError:
        return _simple_optimize(close_prices, pop_size, n_generations)


def _fitness(params: list[float], close: np.ndarray) -> float:
    """Evaluate fitness (Sharpe ratio) of SMA crossover parameters."""
    fast = max(2, int(params[0]))
    slow = max(fast + 1, int(params[1]))

    if slow >= len(close):
        return -10.0

    # Compute SMAs
    fast_sma = _rolling_mean(close, fast)
    slow_sma = _rolling_mean(close, slow)

    min_len = min(len(fast_sma), len(slow_sma))
    fast_sma = fast_sma[-min_len:]
    slow_sma = slow_sma[-min_len:]
    prices = close[-min_len:]

    # Generate signals
    signals = (fast_sma > slow_sma).astype(float)

    # Calculate returns
    price_returns = np.diff(prices) / prices[:-1]
    strategy_returns = signals[:-1] * price_returns

    if len(strategy_returns) == 0 or np.std(strategy_returns) == 0:
        return -10.0

    # Sharpe ratio (annualized)
    sharpe = np.mean(strategy_returns) / np.std(strategy_returns) * np.sqrt(252)
    return float(sharpe)


def _rolling_mean(arr: np.ndarray, window: int) -> np.ndarray:
    """Compute rolling mean."""
    cumsum = np.cumsum(arr)
    cumsum[window:] = cumsum[window:] - cumsum[:-window]
    return cumsum[window - 1:] / window


def _deap_optimize(close, pop_size, n_generations, cx_prob, mut_prob):
    """Full genetic algorithm using DEAP library."""
    from deap import base, creator, tools, algorithms
    import random

    # Avoid re-creating classes if they exist
    if not hasattr(creator, "FitnessMax"):
        creator.create("FitnessMax", base.Fitness, weights=(1.0,))
    if not hasattr(creator, "Individual"):
        creator.create("Individual", list, fitness=creator.FitnessMax)

    toolbox = base.Toolbox()

    # Gene ranges: fast_period [5, 50], slow_period [20, 200]
    toolbox.register("fast", random.randint, 5, 50)
    toolbox.register("slow", random.randint, 20, 200)
    toolbox.register(
        "individual",
        tools.initCycle,
        creator.Individual,
        (toolbox.fast, toolbox.slow),
        n=1,
    )
    toolbox.register("population", tools.initRepeat, list, toolbox.individual)

    def eval_individual(ind):
        return (_fitness(ind, close),)

    toolbox.register("evaluate", eval_individual)
    toolbox.register("mate", tools.cxBlend, alpha=0.5)
    toolbox.register("mutate", tools.mutGaussian, mu=0, sigma=10, indpb=0.5)
    toolbox.register("select", tools.selTournament, tournsize=3)

    # Run evolution
    pop = toolbox.population(n=pop_size)
    stats = tools.Statistics(lambda ind: ind.fitness.values)
    stats.register("max", np.max)
    stats.register("avg", np.mean)

    pop, logbook = algorithms.eaSimple(
        pop, toolbox,
        cxpb=cx_prob, mutpb=mut_prob,
        ngen=n_generations, stats=stats,
        verbose=False,
    )

    # Extract best
    best = tools.selBest(pop, k=1)[0]
    best_params = [max(5, best[0]), max(best[0] + 1, best[1])]
    best_fitness = best.fitness.values[0]

    gen_log = [
        {"generation": rec["gen"], "max_fitness": round(rec["max"], 4), "avg_fitness": round(rec["avg"], 4)}
        for rec in logbook
    ]

    return best_params, best_fitness, gen_log


def _simple_optimize(close, pop_size, n_generations):
    """Fallback: grid-search style optimization without DEAP."""
    rng = np.random.default_rng(seed=42)
    best_params = [10, 50]
    best_fitness = -10.0
    gen_log = []

    # Random search as fallback
    for gen in range(n_generations):
        candidates = []
        for _ in range(pop_size):
            fast = int(rng.integers(5, 50))
            slow = int(rng.integers(fast + 5, 200))
            fit = _fitness([fast, slow], close)
            candidates.append(([fast, slow], fit))

        candidates.sort(key=lambda x: x[1], reverse=True)
        gen_best = candidates[0]
        avg_fit = np.mean([c[1] for c in candidates])

        if gen_best[1] > best_fitness:
            best_fitness = gen_best[1]
            best_params = gen_best[0]

        gen_log.append({
            "generation": gen,
            "max_fitness": round(gen_best[1], 4),
            "avg_fitness": round(float(avg_fit), 4),
        })

    return best_params, best_fitness, gen_log
