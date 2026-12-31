from pyspark.ml import Pipeline

from trainer import build_pipeline


def test_build_pipeline_stages():
    pl = build_pipeline("random_forest", "churned")
    assert isinstance(pl, Pipeline)
    assert len(pl.getStages()) == 7
