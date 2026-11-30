#!/usr/bin/env python3
"""
Finalize Day 16 · Track B submission files from completed blind review labels.

Reads:
  - B/evidence/candidates_raw.json
  - B/evidence/blind_review/review_labels.csv (with verified=true/false filled)
  - data/coco2017/annotations/instances_val2017.json

Writes:
  - B/evidence/selected.csv
  - B/data_manifest.csv
  - B/evidence/summary_metrics.json
  - B/evidence/examples_grid.png (only images with share_allowed=yes)
"""

import argparse
import hashlib
import json
from datetime import date
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from PIL import Image, ImageOps


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def share_allowed_for_license(lic_id: int) -> str:
    # COCO licenses:
    # 1: Attribution-NonCommercial-ShareAlike, 2: Attribution-NonCommercial,
    # 3: Attribution-NonCommercial-NoDerivs, 4: Attribution,
    # 5: Attribution-ShareAlike, 6: Attribution-NoDerivs, 7: No known copyright restrictions
    # For academic lab submission with attribution & unmodified originals, CC licenses allow sharing;
    # we keep strict policy: CC-BY (4), CC-BY-SA (5), CC-BY-NC (2), CC-BY-NC-SA (1), No known restrictions (7) -> yes
    # NoDerivs (3, 6) -> yes only unmodified, or conservative "no" for cropped/annotated collages.
    if lic_id in {1, 2, 4, 5, 7}:
        return "yes"
    return "no"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--coco-dir", type=Path, default=Path("data/coco2017"))
    parser.add_argument("--track-dir", type=Path, default=Path("B"))
    parser.add_argument("--checked-by", type=str, default="NHOM-B")
    parser.add_argument("--access-date", type=str, default=str(date.today()))
    args = parser.parse_args()

    raw = json.loads((args.track_dir / "evidence" / "candidates_raw.json").read_text(encoding="utf-8"))
    rev_df = pd.read_csv(args.track_dir / "evidence" / "blind_review" / "review_labels.csv", dtype=str).fillna("")

    verified_map = {}
    notes_map = {}
    for _, row in rev_df.iterrows():
        v = row["verified"].strip().lower()
        if v not in {"true", "false"}:
            raise ValueError(f"Unverified sample {row['blind_id']} ({row['sample_id']}): verified='{v}'")
        verified_map[int(row["image_id"])] = v
        notes_map[int(row["image_id"])] = row.get("notes", "").strip()

    with open(args.coco_dir / "annotations" / "instances_val2017.json", "r", encoding="utf-8") as f:
        coco = json.load(f)
    lic_map = {lic["id"]: lic for lic in coco["licenses"]}
    img_map = {im["id"]: im for im in coco["images"]}
    scene_map = {int(k): v for k, v in raw["scene_map"].items()}

    # 1. Build B/evidence/selected.csv
    selected_rows = []
    for method_key in ["baseline", "proposed"]:
        for r in raw[method_key]:
            img_id = int(r["image_id"])
            sample_id = f"coco-{img_id:012d}"
            selected_rows.append(
                {
                    "method": method_key,
                    "rank": int(r["rank"]),
                    "sample_id": sample_id,
                    "verified": verified_map[img_id],
                    "reference": f"evidence/blind_review/review_labels.csv#{sample_id}",
                }
            )
    sel_df = pd.DataFrame(selected_rows)
    sel_path = args.track_dir / "evidence" / "selected.csv"
    sel_df.to_csv(sel_path, index=False, encoding="utf-8")

    # 2. Build B/data_manifest.csv for all unique selected samples
    unique_ids = sorted(verified_map.keys())
    manifest_rows = []
    for img_id in unique_ids:
        im = img_map[img_id]
        lic = lic_map[im["license"]]
        sample_id = f"coco-{img_id:012d}"
        local_img = args.coco_dir / "val2017" / im["file_name"]
        src_url = im.get("flickr_url") or im.get("coco_url") or "https://cocodataset.org/#download"
        manifest_rows.append(
            {
                "sample_id": sample_id,
                "source_name": "COCO 2017 val",
                "source_url": src_url,
                "source_version": "2017-val",
                "source_item_id": str(img_id),
                "access_date": args.access_date,
                "license_ref": f"{lic['name']} ({lic['url']})",
                "rights_status": "allowed",
                "approved_use": "lab",
                "rights_checked_on": args.access_date,
                "rights_checked_by": args.checked_by,
                "share_allowed": share_allowed_for_license(im["license"]),
                "transformations": "none",
                "checksum": f"sha256:{sha256_file(local_img)}",
                "role": "pool",
                "group_id": scene_map[img_id],
            }
        )
    man_df = pd.DataFrame(manifest_rows)
    man_path = args.track_dir / "data_manifest.csv"
    man_df.to_csv(man_path, index=False, encoding="utf-8")

    # 3. Compute metrics
    metrics = {}
    for method_key in ["baseline", "proposed"]:
        sub = sel_df[sel_df["method"] == method_key]
        k = len(sub)
        tp = int((sub["verified"] == "true").sum())
        ids = [int(s.replace("coco-", "")) for s in sub["sample_id"]]
        scenes = sorted({scene_map[i] for i in ids})
        tp_scenes = sorted({scene_map[i] for i in ids if verified_map[i] == "true"})
        metrics[method_key] = {
            "k": k,
            "tp": tp,
            "precision_at_k": round(tp / k, 4) if k else 0.0,
            "precision_pct": round(100.0 * tp / k, 2) if k else 0.0,
            "distinct_scenes_in_topk": len(scenes),
            "distinct_scenes_in_tp": len(tp_scenes),
        }

    metrics["delta_pp"] = round(metrics["proposed"]["precision_pct"] - metrics["baseline"]["precision_pct"], 2)
    metrics["overlap_count"] = len(raw["overlap_image_ids"])
    metrics["total_unique_reviewed"] = len(unique_ids)
    metrics["total_distinct_scenes"] = len(set(scene_map.values()))

    met_path = args.track_dir / "evidence" / "summary_metrics.json"
    met_path.write_text(json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8")

    # 4. Build share-safe qualitative examples figure (3 TP + 3 FP, strictly share_allowed=yes)
    import textwrap
    share_ok = {int(r["source_item_id"]) for r in manifest_rows if r["share_allowed"] == "yes"}
    prop_tps = [("Proposed ĐÚNG (TP)", r) for r in raw["proposed"] if verified_map[int(r["image_id"])] == "true" and int(r["image_id"]) in share_ok]
    base_tps = [("Baseline ĐÚNG (TP)", r) for r in raw["baseline"] if verified_map[int(r["image_id"])] == "true" and int(r["image_id"]) in share_ok and int(r["image_id"]) not in {int(x[1]["image_id"]) for x in prop_tps}]
    tp_panels = (prop_tps + base_tps)[:3]
    prop_fps = [("Proposed SAI (FP)", r) for r in raw["proposed"] if verified_map[int(r["image_id"])] == "false" and int(r["image_id"]) in share_ok][:3]
    panels = tp_panels + prop_fps

    if panels:
        ncols = 3
        nrows = (len(panels) + ncols - 1) // ncols
        fig, axes = plt.subplots(nrows, ncols, figsize=(16, 5.6 * nrows), dpi=130)
        axes = axes.flatten() if hasattr(axes, "flatten") else [axes]
        for ax, (tag, r) in zip(axes, panels):
            img_id = int(r["image_id"])
            im_path = args.coco_dir / "val2017" / img_map[img_id]["file_name"]
            with Image.open(im_path) as im:
                ax.imshow(ImageOps.exif_transpose(im).convert("RGB"))
            note = notes_map.get(img_id, "")
            wrapped = "\n".join(textwrap.wrap(note, width=48)) if note else ""
            lic_name = lic_map[img_map[img_id]["license"]]["name"].replace(" License", "")
            title = f"{tag} | rank #{r['rank']} | coco-{img_id:012d}\n[{lic_name}]"
            if wrapped:
                title += f"\n{wrapped}"
            ax.set_title(title, fontsize=9.5, fontweight="bold")
            ax.axis("off")
        for ax in axes[len(panels) :]:
            ax.axis("off")
        plt.tight_layout()
        fig.savefig(args.track_dir / "evidence" / "examples_grid.png", bbox_inches="tight")
        plt.close(fig)

    print(json.dumps(metrics, indent=2, ensure_ascii=False))
    print(f"Wrote: {sel_path}, {man_path}, {met_path}")


if __name__ == "__main__":
    main()
