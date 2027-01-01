"""stats_utils.py - small, testable statistics helpers shared by the analysis scripts."""
import numpy as np
from scipy import stats


def summarize(diff, rng, n_boot=10000):
    """
    Summarise per-player differences: mean, percentile-bootstrap 95% CI, effect size d_z (mean / SD),
    how many players are above zero, and the exact Wilcoxon signed-rank p-value.
    `rng` is a numpy Generator so results are reproducible.
    """
    diff = np.asarray(diff, float)
    boots = rng.choice(diff, (n_boot, len(diff))).mean(axis=1)
    sd = diff.std(ddof=1)
    p = np.nan
    if len(diff) >= 5 and (diff != 0).any():
        p = stats.wilcoxon(diff, method="exact").pvalue
    return dict(n_players=len(diff), mean_diff=diff.mean(), ci_low=np.percentile(boots, 2.5),
                ci_high=np.percentile(boots, 97.5), d_z=diff.mean() / sd if sd > 0 else np.nan,
                players_up=int((diff > 0).sum()), wilcoxon_p=p)
