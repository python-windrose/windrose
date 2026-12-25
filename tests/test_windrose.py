import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from numpy.testing import assert_allclose
from pandas.testing import assert_frame_equal

from windrose import (
    DEFAULT_THETA_LABELS,
    WindroseAxes,
    clean,
    clean_df,
    plot_windrose,
)

matplotlib.use("Agg")  # noqa
# Create wind speed and direction variables
N = 500
ws = np.random.random(N) * 6
wd = np.random.random(N) * 360

df = pd.DataFrame({"speed": ws, "direction": wd})


def test_windrose_pd_not_default_names():
    kind = "scatter"
    df_not_default_names = pd.DataFrame(
        {"wind_speed": ws, "wind_direction": wd},
    )
    plot_windrose(
        df_not_default_names,
        kind=kind,
        alpha=0.2,
        var_name="wind_speed",
        direction_name="wind_direction",
    )


def test_windrose_clean():
    direction = np.array([1.0, 1.0, 1.0, np.nan, np.nan, np.nan])
    var = np.array([2.0, 0.0, np.nan, 2.0, 0.0, np.nan])
    actual_direction, actual_var = clean(direction, var)
    expected_direction = np.array([1.0])
    expected_var = np.array([2.0])
    assert_allclose(actual_direction, expected_direction)
    assert_allclose(actual_var, expected_var)


def test_windrose_clean_df():
    df = pd.DataFrame(
        {
            "direction": [1.0, 1.0, 1.0, np.nan, np.nan, np.nan],
            "speed": [2.0, 0.0, np.nan, 2.0, 0.0, np.nan],
        },
    )
    actual_df = clean_df(df)
    expected_df = pd.DataFrame(
        {
            "direction": [1.0],
            "speed": [2.0],
        },
    )
    assert_frame_equal(actual_df, expected_df)


def test_theta_labels():
    # Ensure default theta_labels are correct
    ax = WindroseAxes.from_ax()
    theta_labels = [t.get_text() for t in ax.get_xticklabels()]
    assert theta_labels == DEFAULT_THETA_LABELS
    plt.close()

    # Ensure theta_labels are changed when specified
    ax = WindroseAxes.from_ax(theta_labels=list("abcdefgh"))
    theta_labels = [t.get_text() for t in ax.get_xticklabels()]
    assert theta_labels == ["a", "b", "c", "d", "e", "f", "g", "h"]
    plt.close()


def test_windrose_incorrect_bins_specified():
    ax = WindroseAxes.from_ax()
    with pytest.raises(ValueError) as exc_info:
        ax.bar(direction=wd, var=ws, bins=[1, 2, 3])

    (msg,) = exc_info.value.args
    assert msg == (
        "the first value provided in bins must be less than or equal to the minimum "
        "value of the wind speed data. Did you mean: bins=(0, 1, 2, 3) ? "
        "If you want to exclude values below a certain threshold, "
        "try setting calm_limit=1."
    )


def test_windrose_incorrect_bins_in_combination_with_calm_limit():
    ax = WindroseAxes.from_ax()
    with pytest.raises(ValueError) as exc_info:
        ax.bar(direction=wd, var=ws, bins=[1, 2, 3], calm_limit=2)

    (msg,) = exc_info.value.args
    assert msg == "the lowest value in bins must be >= 2 (=calm_limits)"


@pytest.mark.parametrize(
    ("mode", "values"),
    [
        ("mean_values", [4, 6]),
        ("weibull_factors", [(4, 2), (6, 2)]),
    ],
)
@pytest.mark.parametrize("calm_limit", [None, 1])
def test_normed_statistical_input(monkeypatch, mode, values, calm_limit):
    # The two frequencies generate three and two samples after truncation.
    speeds = iter([1, 2, 3, 4, 5])
    monkeypatch.setattr("random.weibullvariate", lambda *_: next(speeds))
    ax = WindroseAxes.from_ax()
    ax.bar(
        np.array([0, 90]),
        np.array(values),
        frequency=[0.00035, 0.00025],
        normed=True,
        calm_limit=calm_limit,
        bins=[0 if calm_limit is None else 1, 4],
        nsector=4,
        **{mode: True},
    )
    plt.close(ax.figure)
    assert_allclose(
        ax._info["table"].sum(axis=0),
        [60 if calm_limit is None else 40, 40, 0, 0],
    )
    if calm_limit is not None:
        assert ax.calm_count == 20


@pytest.mark.parametrize(
    ("frequency", "message"),
    [
        (0, "frequency produced no simulated wind speeds"),
        (0.00001, "frequency produced no simulated wind speeds"),
        (0.0001, "No wind speeds exceed calm_limit"),
    ],
)
def test_no_statistical_samples_to_plot(monkeypatch, frequency, message):
    monkeypatch.setattr("random.weibullvariate", lambda *_: 1)
    ax = WindroseAxes.from_ax()
    with pytest.raises(ValueError, match=message):
        ax.bar(
            np.array([0]),
            np.array([1.1]),
            mean_values=True,
            frequency=[frequency],
            normed=True,
            calm_limit=1,
            bins=[1, 2],
        )
    plt.close(ax.figure)
