"""Build a portable Power BI project from the adjusted estimates, with no absolute paths."""

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BI = ROOT / "powerbi"
REPORT = BI / "Incrementality.Report"
MODEL = BI / "Incrementality.SemanticModel"
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/"


def save(path, obj):
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(json.dumps(obj, indent=2) + "\n")


def definition(path, schema, **fields):
    save(path, {"$schema": SCHEMA + schema + "/schema.json", **fields})


def semantic_model():
    with (ROOT / "outputs/policies.csv").open() as handle:
        records = [r for r in csv.DictReader(handle) if r["metric"] == "adjusted"]
    columns = []
    for key in records[0]:
        text = key in ["policy", "metric"]
        columns.append(
            {
                "name": key,
                "sourceColumn": key,
                "dataType": "string"
                if text
                else ("int64" if key == "reach" else "double"),
                "summarizeBy": "none",
            }
        )
    types = ", ".join(
        c["name"] + (" = text" if c["dataType"] == "string" else " = number")
        for c in columns
    )
    rows = [
        "{"
        + ", ".join(
            json.dumps(v) if k in ("policy", "metric") else v for k, v in record.items()
        )
        + "}"
        for record in records
    ]
    expression = "#table(type table [" + types + "], {\n" + ",\n".join(rows) + "\n})"
    partition = {
        "name": "Policies",
        "mode": "import",
        "source": {"type": "m", "expression": expression},
    }
    measures = {
        "Selected reach (%)": "SELECTEDVALUE(Policies[reach],20)",
        "Response lift": 'VAR r = [Selected reach (%)] RETURN CALCULATE(MAX(Policies[estimate]), Policies[policy]="response", Policies[reach]=r)',
        "Uplift model": 'VAR r = [Selected reach (%)] RETURN CALCULATE(MAX(Policies[estimate]), Policies[policy]="uplift", Policies[reach]=r)',
        "Random targeting": 'VAR r = [Selected reach (%)] RETURN CALCULATE(MAX(Policies[estimate]), Policies[policy]="random", Policies[reach]=r)',
        "Paired difference": "[Response lift] - [Uplift model]",
        "Selected policy value": "VAR r = [Selected reach (%)] RETURN CALCULATE(MAX(Policies[estimate]),Policies[reach]=r)",
    }
    dax = [
        {"name": k, "expression": v, "formatString": "0.0"} for k, v in measures.items()
    ]
    table = {
        "name": "Policies",
        "columns": columns,
        "measures": dax,
        "partitions": [partition],
    }
    save(
        MODEL / "model.bim",
        {
            "compatibilityLevel": 1550,
            "model": {
                "culture": "en-US",
                "defaultPowerBIDataSourceVersion": "powerBI_V3",
                "tables": [table],
            },
        },
    )
    (BI / "measures.dax").write_text(
        "\n\n".join(f"{k} = {v}" for k, v in measures.items())
    )


def report():
    folder = REPORT / "definition"
    page = "e934bc401cd078b3bd44"
    definition(
        folder / "version.json",
        "report/definition/versionMetadata/1.0.0",
        version="2.0.0",
    )
    definition(
        folder / "report.json",
        "report/definition/report/2.0.0",
        themeCollection={
            "baseTheme": {
                "name": "CY24SU06",
                "reportVersionAtImport": {
                    "visual": "2.1.0",
                    "report": "2.0.0",
                    "page": "1.0.0",
                },
                "type": "SharedResources",
            }
        },
        resourcePackages=[],
    )
    definition(
        folder / "pages/pages.json",
        "report/definition/pagesMetadata/1.0.0",
        pageOrder=[page],
        activePageName=page,
    )
    directory = folder / "pages" / page
    definition(
        directory / "page.json",
        "report/definition/page/1.0.0",
        name=page,
        displayName="Incrementality | Adjusted conversions per 100k",
        displayOption="FitToPage",
        width=1280,
        height=720,
    )

    def visual(index, kind, x, y, width, height, **roles):
        state = {}
        for role, names in roles.items():
            projections = []
            for key in names:
                field = "Column" if key in ["reach", "policy"] else "Measure"
                selector = {
                    "Expression": {"SourceRef": {"Entity": "Policies"}},
                    "Property": key,
                }
                projections.append(
                    {"field": {field: selector}, "queryRef": "Policies." + key}
                )
            state[role] = {"projections": projections}
        name = f"{index:020x}"
        definition(
            directory / "visuals" / name / "visual.json",
            "report/definition/visualContainer/2.1.0",
            name=name,
            position={
                "x": x,
                "y": y,
                "z": index,
                "width": width,
                "height": height,
                "tabOrder": index,
            },
            visual={
                "visualType": kind,
                "query": {"queryState": state},
                "drillFilterOtherVisuals": True,
            },
        )

    visual(1, "slicer", 10, 5, 320, 120, Values=["reach"])
    for i, key in enumerate(
        ["Response lift", "Uplift model", "Random targeting", "Paired difference"]
    ):
        visual(i + 2, "card", 340 + i * 234, 5, 227, 120, Values=[key])
    visual(
        6,
        "lineChart",
        10,
        150,
        710,
        540,
        Category=["reach"],
        Y=["Response lift", "Uplift model", "Random targeting"],
    )
    visual(
        7,
        "clusteredBarChart",
        740,
        150,
        520,
        540,
        Category=["policy"],
        Y=["Selected policy value"],
    )


if __name__ == "__main__":
    definition(
        BI / "Incrementality.pbip",
        "pbipProperties/1.0.0",
        version="1.0",
        artifacts=[{"report": {"path": "Incrementality.Report"}}],
        settings={"enableAutoRecovery": True},
    )
    definition(
        MODEL / "definition.pbism",
        "semanticModel/definitionProperties/1.0.0",
        version="1.0",
        settings={},
    )
    definition(
        REPORT / "definition.pbir",
        "report/definitionProperties/2.0.0",
        version="4.0",
        datasetReference={"byPath": {"path": "../Incrementality.SemanticModel"}},
    )
    semantic_model()
    report()
