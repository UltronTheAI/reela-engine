import json
from pathlib import Path
from reela.analytics import ReelAnalytics, analyze
from reela.director import direct_scenes
from reela.hooks import generate_candidates, select_hook
from reela.variants import generate_variants

def test_hook_selection_is_fact_preserving_and_scored():
    candidates=generate_candidates(["At 18, he built his own database"])
    selected=select_hook(candidates)
    assert selected.selected and "database" in selected.text.lower()
    assert all(c.factual_basis for c in candidates)

def test_director_assigns_roles_and_semantic_layouts():
    scenes=direct_scenes(["At 18, he built his own database.","A newspaper recognized his work.","The journey continues."],[2,2,2])
    assert scenes[0].role == "primary_hook"
    assert scenes[1].layout_preset == "newspaper_collage"
    assert scenes[0].camera_effect == "punch_in"

def test_analytics_maps_dropoff_to_scene_without_causal_claim():
    report=analyze(ReelAnalytics.from_dict({"views":100,"retention":{"3s":.7,"10s":.2}}), [{"id":"s1","start_seconds":0,"end_seconds":5,"narrative":{"role":"primary_hook"}},{"id":"s2","start_seconds":5,"end_seconds":12,"narrative":{"role":"context"}}])
    assert report["early_dropoffs"][0]["scene_id"] == "s2"
    assert "correlation" in report["causality"]

def test_variants_only_change_requested_variable():
    bp={"scenes":[{"id":"s1","captions":[{"text":"old"}],"narrative":{}}]}
    out=generate_variants(bp,[{"name":"control","variable":"hook","value":"new"}])
    assert out[0]["scenes"][0]["captions"][0]["text"] == "new"
    assert out[0]["variant"]["variable"] == "hook"
