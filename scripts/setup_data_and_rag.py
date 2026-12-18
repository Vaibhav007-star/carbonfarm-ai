"""
CarbonFarm Step 2 Bootstrap Script: Data Pipeline, ML Training & RAG Vector Store.

Run once before starting the backend or tests:
    .venv\\Scripts\\python.exe scripts/setup_data_and_rag.py
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import chromadb
from chromadb.api.types import Documents, EmbeddingFunction, Embeddings

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from agents.real_data_fetcher import fetch_real_site_baselines  # noqa: E402
from models.train_soc_model import train_and_save_soc_model  # noqa: E402


class DeterministicNgramEmbedding(EmbeddingFunction[Documents]):
    """
    Offline-safe deterministic embedding function using character + word n-gram hashing.
    Guarantees ChromaDB works with zero external model downloads or API keys.
    """

    def __init__(self, dim: int = 256) -> None:
        self.dim = dim

    def __call__(self, input: Documents) -> Embeddings:  # noqa: A002
        vectors: list[list[float]] = []
        for doc in input:
            vec = [0.0] * self.dim
            tokens = [t.strip(".,:;()[]{}\"'`").lower() for t in doc.split()]
            for tok in tokens:
                if not tok:
                    continue
                h = int(hashlib.blake2b(tok.encode("utf-8"), digest_size=4).hexdigest(), 16)
                vec[h % self.dim] += 1.0
                if len(tok) >= 4:
                    for i in range(len(tok) - 2):
                        tri = tok[i : i + 3]
                        ht = int(
                            hashlib.blake2b(tri.encode("utf-8"), digest_size=4).hexdigest(),
                            16,
                        )
                        vec[ht % self.dim] += 0.35
            norm = sum(v * v for v in vec) ** 0.5
            if norm > 0:
                vec = [v / norm for v in vec]
            vectors.append(vec)
        return vectors


def build_sample_farms_geojson(output_path: Path) -> int:
    """Create 6 realistic Indian smallholder farm polygons across key agro-climatic zones."""
    farms = [
        {
            "farm_id": "IN-PB-001",
            "name": "Ludhiana Green Wheat Plot",
            "farmer_name": "Harpreet Singh",
            "state": "Punjab",
            "district": "Ludhiana",
            "agro_zone": "Trans-Gangetic Plains",
            "area_ha": 2.4,
            "soil_ph": 7.4,
            "clay_pct": 24.0,
            "sand_pct": 46.0,
            "baseline_soc_g_kg": 5.8,
            "annual_rainfall_mm": 730,
            "mean_temp_c": 24.2,
            "current_practice": "Conventional Tillage",
            "simulated_burn_risk": False,
            "coords": [
                [75.8210, 30.8920],
                [75.8226, 30.8920],
                [75.8226, 30.8934],
                [75.8210, 30.8934],
                [75.8210, 30.8920],
            ],
        },
        {
            "farm_id": "IN-MH-002",
            "name": "Vidarbha Black-Soil Cotton-Soy",
            "farmer_name": "Sunita Deshmukh",
            "state": "Maharashtra",
            "district": "Yavatmal",
            "agro_zone": "Central Plateau & Hills",
            "area_ha": 3.1,
            "soil_ph": 7.6,
            "clay_pct": 44.0,
            "sand_pct": 22.0,
            "baseline_soc_g_kg": 6.4,
            "annual_rainfall_mm": 980,
            "mean_temp_c": 27.1,
            "current_practice": "Conventional Tillage",
            "simulated_burn_risk": False,
            "coords": [
                [78.1200, 20.3880],
                [78.1219, 20.3880],
                [78.1219, 20.3895],
                [78.1200, 20.3895],
                [78.1200, 20.3880],
            ],
        },
        {
            "farm_id": "IN-MP-003",
            "name": "Sehore Regenerative Soybean",
            "farmer_name": "Rajesh Patidar",
            "state": "Madhya Pradesh",
            "district": "Sehore",
            "agro_zone": "Central Plateau & Vindhyan",
            "area_ha": 4.2,
            "soil_ph": 7.1,
            "clay_pct": 38.0,
            "sand_pct": 28.0,
            "baseline_soc_g_kg": 7.2,
            "annual_rainfall_mm": 1150,
            "mean_temp_c": 25.4,
            "current_practice": "No-Till + Cover Crop",
            "simulated_burn_risk": False,
            "coords": [
                [77.0810, 23.2010],
                [77.0832, 23.2010],
                [77.0832, 23.2028],
                [77.0810, 23.2028],
                [77.0810, 23.2010],
            ],
        },
        {
            "farm_id": "IN-TN-004",
            "name": "Thanjavur Cauvery Delta Paddy",
            "farmer_name": "Karthik Sundaram",
            "state": "Tamil Nadu",
            "district": "Thanjavur",
            "agro_zone": "East Coast Plains",
            "area_ha": 1.6,
            "soil_ph": 6.6,
            "clay_pct": 35.0,
            "sand_pct": 31.0,
            "baseline_soc_g_kg": 8.1,
            "annual_rainfall_mm": 1060,
            "mean_temp_c": 28.5,
            "current_practice": "Conventional Flooded Paddy",
            "simulated_burn_risk": False,
            "coords": [
                [79.1310, 10.7860],
                [79.1322, 10.7860],
                [79.1322, 10.7872],
                [79.1310, 10.7872],
                [79.1310, 10.7860],
            ],
        },
        {
            "farm_id": "IN-AS-005",
            "name": "Jorhat Agroforestry Spice Garden",
            "farmer_name": "Bimala Bora",
            "state": "Assam",
            "district": "Jorhat",
            "agro_zone": "Eastern Himalayan",
            "area_ha": 1.9,
            "soil_ph": 5.6,
            "clay_pct": 29.0,
            "sand_pct": 37.0,
            "baseline_soc_g_kg": 11.4,
            "annual_rainfall_mm": 2050,
            "mean_temp_c": 23.8,
            "current_practice": "Agroforestry",
            "simulated_burn_risk": False,
            "coords": [
                [94.2150, 26.7560],
                [94.2164, 26.7560],
                [94.2164, 26.7573],
                [94.2150, 26.7573],
                [94.2150, 26.7560],
            ],
        },
        {
            "farm_id": "IN-PB-006",
            "name": "Sangrur Stubble-Burn Alert Plot",
            "farmer_name": "Gurpreet Gill",
            "state": "Punjab",
            "district": "Sangrur",
            "agro_zone": "Trans-Gangetic Plains",
            "area_ha": 3.5,
            "soil_ph": 7.8,
            "clay_pct": 22.0,
            "sand_pct": 50.0,
            "baseline_soc_g_kg": 4.9,
            "annual_rainfall_mm": 680,
            "mean_temp_c": 24.8,
            "current_practice": "Conventional + Residue Burning",
            "simulated_burn_risk": True,
            "coords": [
                [75.8400, 30.2450],
                [75.8419, 30.2450],
                [75.8419, 30.2466],
                [75.8400, 30.2466],
                [75.8400, 30.2450],
            ],
        },
    ]

    features = []
    for f in farms:
        coords = f.pop("coords")
        lon, lat = coords[0][0], coords[0][1]
        real_data = fetch_real_site_baselines(lon, lat)
        for key in (
            "soil_ph",
            "clay_pct",
            "sand_pct",
            "baseline_soc_g_kg",
            "annual_rainfall_mm",
            "mean_temp_c",
        ):
            if key in real_data:
                f[key] = real_data[key]
        f["data_origin"] = (
            " + ".join(real_data["sources"])
            if real_data.get("sources")
            else "Fallback Agro-Climatic Baseline"
        )
        features.append(
            {
                "type": "Feature",
                "properties": f,
                "geometry": {"type": "Polygon", "coordinates": [coords]},
            }
        )

    geojson = {"type": "FeatureCollection", "features": features}
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(geojson, indent=2), encoding="utf-8")
    return len(features)


def chunk_markdown(text: str, source_name: str, max_chars: int = 550) -> list[dict]:
    """Split markdown into clean section-aware chunks for RAG indexing."""
    sections = text.split("\n## ")
    chunks: list[dict] = []
    for idx, section in enumerate(sections):
        block = section if idx == 0 else f"## {section}"
        block = block.strip()
        if not block:
            continue
        if len(block) <= max_chars:
            chunks.append(
                {
                    "id": f"{source_name}_chunk_{len(chunks)}",
                    "text": block,
                    "source": source_name,
                }
            )
        else:
            paragraphs = [p.strip() for p in block.split("\n\n") if p.strip()]
            buf = ""
            for p in paragraphs:
                if len(buf) + len(p) + 2 <= max_chars:
                    buf = f"{buf}\n\n{p}".strip()
                else:
                    if buf:
                        chunks.append(
                            {
                                "id": f"{source_name}_chunk_{len(chunks)}",
                                "text": buf,
                                "source": source_name,
                            }
                        )
                    buf = p
            if buf:
                chunks.append(
                    {
                        "id": f"{source_name}_chunk_{len(chunks)}",
                        "text": buf,
                        "source": source_name,
                    }
                )
    return chunks


def build_rag_vector_store(rag_docs_dir: Path, vector_store_dir: Path) -> int:
    """Index all markdown policy documents into a persistent local ChromaDB collection."""
    vector_store_dir.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(vector_store_dir))
    embed_fn = DeterministicNgramEmbedding()

    # Recreate cleanly so re-running setup is idempotent
    try:
        client.delete_collection("carbon_policy_docs")
    except Exception:
        pass

    collection = client.create_collection(
        name="carbon_policy_docs",
        embedding_function=embed_fn,
        metadata={"hnsw:space": "cosine"},
    )

    all_chunks: list[dict] = []
    for md_file in sorted(rag_docs_dir.glob("*.md")):
        content = md_file.read_text(encoding="utf-8")
        all_chunks.extend(chunk_markdown(content, md_file.name))

    if all_chunks:
        collection.add(
            ids=[c["id"] for c in all_chunks],
            documents=[c["text"] for c in all_chunks],
            metadatas=[{"source": c["source"]} for c in all_chunks],
        )
    return len(all_chunks)


def main() -> None:
    print("[1/3] Generating sample Indian smallholder farm polygons...")
    n_farms = build_sample_farms_geojson(ROOT_DIR / "data" / "sample_farms.geojson")
    print(f"      -> Saved {n_farms} farms to data/sample_farms.geojson")

    print("[2/3] Generating soil dataset & training XGBoost SOC regressor...")
    metrics = train_and_save_soc_model(
        data_path=ROOT_DIR / "data" / "soil_carbon_training.csv",
        model_path=ROOT_DIR / "models" / "soc_model.joblib",
        metrics_path=ROOT_DIR / "models" / "model_metrics.json",
    )
    print(
        f"      -> Model trained (R2={metrics['r2']}, RMSE={metrics['rmse_tco2e_ha']} tCO2e/ha)"
    )

    print("[3/3] Indexing carbon policy docs into ChromaDB vector store...")
    n_chunks = build_rag_vector_store(
        rag_docs_dir=ROOT_DIR / "rag_docs",
        vector_store_dir=ROOT_DIR / "data" / "vector_store",
    )
    print(f"      -> Indexed {n_chunks} policy chunks into data/vector_store/")
    print("CarbonFarm data & RAG setup complete!")


if __name__ == "__main__":
    main()
