"""Controlled, reproducible blueprint variants."""
from __future__ import annotations
from copy import deepcopy

def generate_variants(blueprint: dict, experiments: list[dict]) -> list[dict]:
    result=[]
    for index, experiment in enumerate(experiments):
        name=str(experiment.get("name", f"variant-{index+1}")); variable=str(experiment.get("variable", "hook")); value=experiment.get("value")
        bp=deepcopy(blueprint); bp["variant"]={"id":name,"variable":variable,"value":value,"control":index==0}
        if variable=="hook" and value:
            first=bp.get("scenes", [])[0] if bp.get("scenes") else None
            if first:
                first["captions"][0]["text"]=str(value); first["narrative"]["variant_value"]=value
        elif variable=="profile": bp.setdefault("direction",{})["profile"]=value
        elif variable=="camera":
            for s in bp.get("scenes",[]): s.setdefault("camera",{})["effect"]=value
        elif variable=="cta" and bp.get("scenes"): bp["scenes"][-1]["cta"]=value
        result.append(bp)
    return result
