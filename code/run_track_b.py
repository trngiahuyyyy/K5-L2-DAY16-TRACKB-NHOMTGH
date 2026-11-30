#!/usr/bin/env python3
"""
Day 16 · Track B · Rare Scenario Retrieval on COCO 2017 val
Scenario: "Người đi xe máy chở từ 2 người trở lên trên cùng một chiếc xe trên đường phố."

Compares on the same fixed pool (5,000 COCO val2017 images):
  - baseline: Metadata filter (COCO annotations: motorcycle & >=2 person) + random sample (seed=49)
  - proposed: Zero-leakage coarse-to-fine 2-stage visual pipeline (seed=null, deterministic):
      Stage 1 (High-Recall Screening): Global CLIP ViT-B/32 recalls top M=500 images containing
          motorcycles/scooters with people (avoiding negative prompts that suppress mixed street traffic).
      Stage 2 (High-Precision Co-Riding Verification): YOLO11n detects motorcycles & persons on the
          500 recalled images, verifies >=2 persons tightly co-mounted on the SAME motorcycle,
          and applies local zoomed-crop contrastive CLIP + outdoor-street context verification.
"""

import argparse
import json
import math
import os
import random
from collections import defaultdict
from pathlib import Path

os.environ.setdefault("YOLO_CONFIG_DIR", str(Path("data/models/.ultralytics").resolve()))
os.environ.setdefault("MPLCONFIGDIR", str(Path("data/models/.matplotlib").resolve()))

import clip
import imagehash
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
from PIL import Image, ImageOps
from tqdm import tqdm
from ultralytics import YOLO


# Stage 1: High-recall broad motorcycle/scooter + riders queries
STAGE1_PROMPTS = [
    "a photo of people riding a motorcycle or scooter on a street",
    "two people riding together on a motorbike in traffic",
    "motorcycles and scooters with riders on a city road",
    "a motorbike carrying a driver and passenger on a street",
]

# Stage 2 (local crop): Fine-grained contrastive prompts on zoomed motorcycle+riders crop
CROP_POSITIVE_PROMPTS = [
    "two people sitting together riding on the same motorcycle",
    "a motorcycle driver with a passenger sitting behind on one motorbike",
    "two or three people riding together on a single scooter",
    "a couple riding double on one motorcycle on a road",
]

CROP_NEGATIVE_PROMPTS = [
    "one single rider alone on a motorcycle",
    "an empty parked motorcycle with nobody riding it",
    "people standing next to a parked motorcycle",
    "people riding a bicycle",
    "a painting or poster or window display of a motorcycle",
    "a four-wheel ATV quad bike",
]

# Stage 2 (global context): Real outdoor street/road vs indoor/exhibition/artwork
STREET_POSITIVE_PROMPTS = [
    "a real outdoor photograph of a street or road with traffic",
    "an outdoor city street or highway scene",
]

STREET_NEGATIVE_PROMPTS = [
    "an indoor exhibition hall or museum display",
    "a vintage painting, drawing, or storefront advertisement poster",
    "a motocross race on a dirt track or forest trail",
]


def load_coco_metadata(ann_path: Path):
    with open(ann_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    lic_map = {lic["id"]: lic for lic in data["licenses"]}
    cat_map = {cat["id"]: cat["name"] for cat in data["categories"]}
    img_map = {im["id"]: im for im in data["images"]}
    img_cats = defaultdict(list)
    for ann in data["annotations"]:
        img_cats[ann["image_id"]].append(cat_map[ann["category_id"]])
    return img_map, lic_map, img_cats


def run_baseline_metadata(img_map, img_cats, k=20, seed=49):
    matched_ids = sorted(
        img_id
        for img_id in img_map
        if "motorcycle" in img_cats[img_id] and img_cats[img_id].count("person") >= 2
    )
    rng = random.Random(seed)
    rng.shuffle(matched_ids)
    selected = matched_ids[:k]
    results = []
    for rank, img_id in enumerate(selected, start=1):
        results.append(
            {
                "method": "baseline",
                "rank": rank,
                "image_id": img_id,
                "file_name": img_map[img_id]["file_name"],
                "meta_motorcycle_count": img_cats[img_id].count("motorcycle"),
                "meta_person_count": img_cats[img_id].count("person"),
            }
        )
    return results, len(matched_ids)


def compute_or_load_clip_embeddings(
    img_ids, img_map, img_dir: Path, cache_dir: Path, device: str, clip_root: str = None, batch_size: int = 64
):
    cache_dir.mkdir(parents=True, exist_ok=True)
    emb_path = cache_dir / "clip_vitb32_val2017.npy"
    id_path = cache_dir / "clip_vitb32_val2017_ids.json"

    model, preprocess = clip.load("ViT-B/32", device=device, download_root=clip_root)
    model.eval()

    if emb_path.exists() and id_path.exists():
        cached_ids = json.loads(id_path.read_text(encoding="utf-8"))
        if cached_ids == img_ids:
            embs = np.load(emb_path)
            print(f"[Cache hit] Loaded CLIP embeddings: {embs.shape}")
            return model, preprocess, embs

    print(f"[Encoding] Computing CLIP ViT-B/32 embeddings for {len(img_ids)} images on {device}...")
    all_embs = []
    batch_tensors = []
    for img_id in tqdm(img_ids, desc="CLIP encode"):
        p = img_dir / img_map[img_id]["file_name"]
        with Image.open(p) as im:
            im_rgb = ImageOps.exif_transpose(im).convert("RGB")
            batch_tensors.append(preprocess(im_rgb))
        if len(batch_tensors) == batch_size:
            x = torch.stack(batch_tensors).to(device)
            with torch.no_grad():
                feats = model.encode_image(x)
                feats = feats / feats.norm(dim=-1, keepdim=True)
            all_embs.append(feats.cpu().numpy().astype(np.float32))
            batch_tensors.clear()

    if batch_tensors:
        x = torch.stack(batch_tensors).to(device)
        with torch.no_grad():
            feats = model.encode_image(x)
            feats = feats / feats.norm(dim=-1, keepdim=True)
        all_embs.append(feats.cpu().numpy().astype(np.float32))

    embs = np.concatenate(all_embs, axis=0)
    np.save(emb_path, embs)
    id_path.write_text(json.dumps(img_ids), encoding="utf-8")
    print(f"[Saved] CLIP embeddings cached to {emb_path}")
    return model, preprocess, embs


def encode_texts(model, prompts, device):
    tokens = clip.tokenize(prompts).to(device)
    with torch.no_grad():
        feats = model.encode_text(tokens)
        feats = feats / feats.norm(dim=-1, keepdim=True)
    return feats.cpu().numpy().astype(np.float32)


def contrastive_prob(img_feats: np.ndarray, pos_embs: np.ndarray, neg_embs: np.ndarray, temp: float = 0.025):
    single = img_feats.ndim == 1
    if single:
        img_feats = img_feats[None, :]
    pos_sim = (img_feats @ pos_embs.T).max(axis=1)
    neg_sim = (img_feats @ neg_embs.T).max(axis=1)
    logits = np.stack([pos_sim / temp, neg_sim / temp], axis=1)
    logits = logits - logits.max(axis=1, keepdims=True)
    exps = np.exp(logits)
    probs = exps[:, 0] / exps.sum(axis=1)
    return float(probs[0]) if single else probs


def box_iou(a, b):
    ix1, iy1 = max(a[0], b[0]), max(a[1], b[1])
    ix2, iy2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    area_a = max(0.0, a[2] - a[0]) * max(0.0, a[3] - a[1])
    area_b = max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])
    denom = area_a + area_b - inter
    return inter / denom if denom > 0 else 0.0


def dedup_boxes(boxes, iou_thr=0.70):
    boxes = sorted(boxes, key=lambda b: b[4], reverse=True)
    kept = []
    for b in boxes:
        if all(box_iou(b, k) < iou_thr for k in kept):
            kept.append(b)
    return kept


def evaluate_spatial_coriding(yolo_model, img_path: Path, clip_model, preprocess, crop_pos_emb, crop_neg_emb, device: str):
    """Detect motorcycles & persons, assign each person to its nearest motorcycle, verify >=2 co-riders on SAME bike."""
    res = yolo_model.predict(str(img_path), conf=0.22, classes=[0, 3], verbose=False)[0]
    motos = []
    persons = []
    if res.boxes is not None and len(res.boxes) > 0:
        for b in res.boxes:
            cls_id = int(b.cls.item())
            conf = float(b.conf.item())
            x1, y1, x2, y2 = [float(v) for v in b.xyxy[0].tolist()]
            if cls_id == 3:
                motos.append((x1, y1, x2, y2, conf))
            elif cls_id == 0:
                persons.append((x1, y1, x2, y2, conf))

    motos = dedup_boxes(motos, iou_thr=0.68)
    persons = dedup_boxes(persons, iou_thr=0.68)

    # Filter out tiny background motorcycles (<22 px)
    motos = [m for m in motos if (m[2] - m[0]) >= 22 and (m[3] - m[1]) >= 22]
    if not motos or len(persons) < 2:
        return {
            "n_motos": len(motos),
            "n_persons": len(persons),
            "max_riders_on_one_moto": 0,
            "has_tight_corider_pair": False,
            "crop_prob": 0.0,
            "geom_score": 0.0,
            "best_moto_conf": max((m[4] for m in motos), default=0.0),
        }

    # Unique assignment: each person is assigned to at most ONE best-matching motorcycle
    # (prevents two riders on two adjacent bikes from both counting onto the same bike!)
    moto_riders = [[] for _ in motos]
    for p in persons:
        px1, py1, px2, py2, pconf = p
        pw = max(1.0, px2 - px1)
        ph = max(1.0, py2 - py1)
        pcx = 0.5 * (px1 + px2)
        pcy = 0.5 * (py1 + py2)

        best_m_idx = None
        best_match_score = -1.0
        for mi, m in enumerate(motos):
            mx1, my1, mx2, my2, mconf = m
            mw = max(1.0, mx2 - mx1)
            mh = max(1.0, my2 - my1)
            mcx = 0.5 * (mx1 + mx2)

            # Person horizontally aligned with motorcycle seat
            horiz_overlap = max(0.0, min(px2, mx2) - max(px1, mx1))
            horiz_ioa = horiz_overlap / pw
            if not ((mx1 - 0.10 * mw <= pcx <= mx2 + 0.10 * mw) and horiz_ioa >= 0.40):
                continue

            # Person vertically mounted on/above motorcycle seat (not standing far below or behind)
            # Head/top above motorcycle upper third; bottom within motorcycle height span
            if not ((py1 < my1 + 0.30 * mh) and (py2 >= my1 + 0.10 * mh) and (py2 <= my2 + 0.12 * mh)):
                continue

            # Scale consistency (person height comparable to motorcycle height)
            if not ((0.48 * mh <= ph <= 2.35 * mh) and (pw <= 1.65 * mw)):
                continue

            # Affinity score: high horizontal overlap + centered on bike + strong vertical overlap
            vert_overlap = max(0.0, min(py2, my2) - max(py1, my1))
            vert_ioa = vert_overlap / min(ph, mh)
            center_pen = abs(pcx - mcx) / mw
            score = horiz_ioa + 0.6 * vert_ioa - 0.35 * center_pen
            if score > best_match_score:
                best_match_score = score
                best_m_idx = mi

        if best_m_idx is not None:
            moto_riders[best_m_idx].append(p)

    # Evaluate only motorcycles with >= 2 assigned riders (or best single-rider fallback)
    candidate_indices = [i for i, rs in enumerate(moto_riders) if len(rs) >= 2]
    if not candidate_indices:
        return {
            "n_motos": len(motos),
            "n_persons": len(persons),
            "max_riders_on_one_moto": max((len(rs) for rs in moto_riders), default=0),
            "has_tight_corider_pair": False,
            "crop_prob": 0.0,
            "geom_score": 0.15 if any(len(rs) == 1 for rs in moto_riders) else 0.0,
            "best_moto_conf": max(m[4] for m in motos),
        }

    with Image.open(img_path) as im:
        im_rgb = ImageOps.exif_transpose(im).convert("RGB")
        W, H = im_rgb.size

        best_info = None
        for mi in candidate_indices:
            m = motos[mi]
            mx1, my1, mx2, my2, mconf = m
            mw = max(1.0, mx2 - mx1)
            mh = max(1.0, my2 - my1)
            matched_riders = moto_riders[mi]

            # Check tight front-to-back co-riding pair on the same seat
            tight_pair = False
            best_pair_conf = 0.0
            for i in range(len(matched_riders)):
                for j in range(i + 1, len(matched_riders)):
                    r1, r2 = matched_riders[i], matched_riders[j]
                    cx1, cx2 = 0.5 * (r1[0] + r1[2]), 0.5 * (r2[0] + r2[2])
                    h1, h2 = max(1.0, r1[3] - r1[1]), max(1.0, r2[3] - r2[1])
                    y2_diff = abs(r1[3] - r2[3])
                    dist_x = abs(cx1 - cx2)
                    h_ratio = min(h1, h2) / max(h1, h2)
                    # Co-riders sit close horizontally, compatible height, and similar vertical seat level
                    if dist_x <= 0.65 * mw and h_ratio >= 0.45 and y2_diff <= 0.45 * mh:
                        tight_pair = True
                        best_pair_conf = max(best_pair_conf, min(r1[4], r2[4]))

            # Build zoomed crop around motorcycle + its matched riders
            xs = [mx1, mx2] + [r[0] for r in matched_riders] + [r[2] for r in matched_riders]
            ys = [my1, my2] + [r[1] for r in matched_riders] + [r[3] for r in matched_riders]
            ux1, uy1, ux2, uy2 = min(xs), min(ys), max(xs), max(ys)
            pad_x = 0.18 * (ux2 - ux1)
            pad_y = 0.18 * (uy2 - uy1)
            crop_box = (
                max(0, int(ux1 - pad_x)),
                max(0, int(uy1 - pad_y)),
                min(W, int(ux2 + pad_x)),
                min(H, int(uy2 + pad_y)),
            )
            crop_im = im_rgb.crop(crop_box)
            with torch.no_grad():
                t = preprocess(crop_im).unsqueeze(0).to(device)
                f = clip_model.encode_image(t)
                f = (f / f.norm(dim=-1, keepdim=True)).cpu().numpy().astype(np.float32)[0]
            crop_prob = contrastive_prob(f, crop_pos_emb, crop_neg_emb, temp=0.025)

            geom_score = (0.85 + 0.15 * best_pair_conf) if tight_pair else 0.55
            cand = {
                "n_motos": len(motos),
                "n_persons": len(persons),
                "max_riders_on_one_moto": len(matched_riders),
                "has_tight_corider_pair": tight_pair,
                "crop_prob": crop_prob,
                "geom_score": geom_score,
                "best_moto_conf": mconf,
            }
            rank_key = 0.50 * cand["crop_prob"] + 0.50 * cand["geom_score"]
            if best_info is None or rank_key > (0.50 * best_info["crop_prob"] + 0.50 * best_info["geom_score"]):
                best_info = cand

    return best_info


def run_proposed(
    img_ids, img_map, img_dir: Path, clip_model, preprocess, img_embs, yolo_model, device: str, top_m=500, k=20
):
    s1_emb = encode_texts(clip_model, STAGE1_PROMPTS, device)
    crop_pos_emb = encode_texts(clip_model, CROP_POSITIVE_PROMPTS, device)
    crop_neg_emb = encode_texts(clip_model, CROP_NEGATIVE_PROMPTS, device)
    street_pos_emb = encode_texts(clip_model, STREET_POSITIVE_PROMPTS, device)
    street_neg_emb = encode_texts(clip_model, STREET_NEGATIVE_PROMPTS, device)

    # Stage 1: High-recall broad retrieval (max similarity over motorcycle-with-people prompts)
    s1_scores = (img_embs @ s1_emb.T).max(axis=1)
    street_probs = contrastive_prob(img_embs, street_pos_emb, street_neg_emb, temp=0.03)

    order = sorted(range(len(img_ids)), key=lambda i: (-float(s1_scores[i]), img_ids[i]))
    top_indices = order[:top_m]

    reranked = []
    for idx in tqdm(top_indices, desc=f"Stage 2 zoom+coriding verify (M={top_m})"):
        img_id = img_ids[idx]
        fname = img_map[img_id]["file_name"]
        st_prob = float(street_probs[idx])
        spatial = evaluate_spatial_coriding(
            yolo_model, img_dir / fname, clip_model, preprocess, crop_pos_emb, crop_neg_emb, device
        )
        c_prob = float(spatial["crop_prob"])
        g_geom = float(spatial["geom_score"])
        m_conf = float(spatial["best_moto_conf"])

        # Combine co-riding geometry + zoomed crop contrastive CLIP + real outdoor street probability
        final_score = 0.45 * g_geom + 0.35 * c_prob + 0.15 * st_prob + 0.05 * m_conf

        reranked.append(
            {
                "method": "proposed",
                "image_id": img_id,
                "file_name": fname,
                "stage1_clip_sim": round(float(s1_scores[idx]), 5),
                "street_context_prob": round(st_prob, 5),
                "crop_clip_prob": round(c_prob, 5),
                "geom_score": round(g_geom, 4),
                "max_riders_on_one_moto": spatial["max_riders_on_one_moto"],
                "has_tight_corider_pair": spatial["has_tight_corider_pair"],
                "n_motos_det": spatial["n_motos"],
                "n_persons_det": spatial["n_persons"],
                "final_score": round(final_score, 5),
            }
        )

    reranked.sort(key=lambda r: (-r["final_score"], r["image_id"]))
    top_k = reranked[:k]
    for rank, row in enumerate(top_k, start=1):
        row["rank"] = rank
    n_ge2 = sum(1 for r in reranked if r["max_riders_on_one_moto"] >= 2)
    print(f"[Stage 2 stats] Found {n_ge2} images with >=2 riders on same motorcycle among top {top_m} recalled")
    return top_k


def assign_scene_groups(unique_ids, img_ids, img_embs, img_map, img_dir: Path, cos_thr=0.92, phash_thr=6):
    id_to_idx = {img_id: i for i, img_id in enumerate(img_ids)}
    sub_embs = np.stack([img_embs[id_to_idx[i]] for i in unique_ids], axis=0)
    sim_mat = sub_embs @ sub_embs.T

    phashes = []
    for img_id in unique_ids:
        with Image.open(img_dir / img_map[img_id]["file_name"]) as im:
            phashes.append(imagehash.phash(im.convert("RGB")))

    n = len(unique_ids)
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    near_pairs = []
    for i in range(n):
        for j in range(i + 1, n):
            cos_sim = float(sim_mat[i, j])
            h_dist = int(phashes[i] - phashes[j])
            if cos_sim >= cos_thr or h_dist <= phash_thr:
                union(i, j)
                near_pairs.append((unique_ids[i], unique_ids[j], round(cos_sim, 4), h_dist))

    comp_map = {}
    scene_id_map = {}
    for i, img_id in enumerate(unique_ids):
        root = find(i)
        if root not in comp_map:
            comp_map[root] = f"scene-{len(comp_map) + 1:02d}"
        scene_id_map[img_id] = comp_map[root]
    return scene_id_map, near_pairs


def build_blind_review(baseline_rows, proposed_rows, img_map, img_dir: Path, out_dir: Path, blind_seed=49):
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("sheet_*.png"):
        old.unlink()

    unique_ids = sorted({r["image_id"] for r in baseline_rows} | {r["image_id"] for r in proposed_rows})
    rng = random.Random(blind_seed)
    shuffled = unique_ids[:]
    rng.shuffle(shuffled)

    review_rows = []
    for idx, img_id in enumerate(shuffled, start=1):
        blind_id = f"BR-{idx:02d}"
        sample_id = f"coco-{img_id:012d}"
        review_rows.append(
            {
                "blind_id": blind_id,
                "sample_id": sample_id,
                "image_id": img_id,
                "file_name": img_map[img_id]["file_name"],
                "verified": "",
                "notes": "",
            }
        )

    df_rev = pd.DataFrame(review_rows)
    csv_path = out_dir / "review_labels.csv"
    df_rev.to_csv(csv_path, index=False, encoding="utf-8")

    per_sheet = 9
    n_sheets = math.ceil(len(review_rows) / per_sheet)
    sheet_paths = []
    for s in range(n_sheets):
        chunk = review_rows[s * per_sheet : (s + 1) * per_sheet]
        fig, axes = plt.subplots(3, 3, figsize=(15, 13), dpi=130)
        axes = axes.flatten()
        for ax, row in zip(axes, chunk):
            p = img_dir / row["file_name"]
            with Image.open(p) as im:
                im_rgb = ImageOps.exif_transpose(im).convert("RGB")
                ax.imshow(im_rgb)
            ax.set_title(f"{row['blind_id']}  |  {row['sample_id']}", fontsize=11, fontweight="bold")
            ax.axis("off")
        for ax in axes[len(chunk) :]:
            ax.axis("off")
        plt.tight_layout()
        sp = out_dir / f"sheet_{s + 1:02d}.png"
        fig.savefig(sp, bbox_inches="tight")
        plt.close(fig)
        sheet_paths.append(str(sp))

    return csv_path, sheet_paths, unique_ids


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--coco-dir", type=Path, default=Path("data/coco2017"))
    parser.add_argument("--out-dir", type=Path, default=Path("B/evidence"))
    parser.add_argument("--k", type=int, default=20)
    parser.add_argument("--top-m", type=int, default=500)
    parser.add_argument("--baseline-seed", type=int, default=49)
    parser.add_argument("--yolo-weights", type=str, default="data/models/yolo11n.pt")
    parser.add_argument("--clip-dir", type=str, default="data/models")
    args = parser.parse_args()

    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"Running Track B pipeline on device={device}, K={args.k}, top_M={args.top_m}, seed={args.baseline_seed}")

    img_dir = args.coco_dir / "val2017"
    ann_path = args.coco_dir / "annotations" / "instances_val2017.json"
    cache_dir = args.coco_dir / "cache"

    img_map, lic_map, img_cats = load_coco_metadata(ann_path)
    img_ids = sorted(img_map.keys())
    print(f"Loaded COCO val2017 pool: {len(img_ids)} images")

    baseline_rows, meta_total = run_baseline_metadata(img_map, img_cats, k=args.k, seed=args.baseline_seed)
    print(f"[Baseline] Metadata matches={meta_total}, sampled K={len(baseline_rows)} (seed={args.baseline_seed})")

    clip_model, preprocess, img_embs = compute_or_load_clip_embeddings(
        img_ids, img_map, img_dir, cache_dir, device=device, clip_root=args.clip_dir
    )

    yolo_model = YOLO(args.yolo_weights)
    proposed_rows = run_proposed(
        img_ids, img_map, img_dir, clip_model, preprocess, img_embs, yolo_model, device=device, top_m=args.top_m, k=args.k
    )
    print(f"[Proposed] Selected top K={len(proposed_rows)} candidates")

    overlap = {r["image_id"] for r in baseline_rows} & {r["image_id"] for r in proposed_rows}
    print(f"[Overlap] Shared images between baseline and proposed: {len(overlap)}")

    csv_path, sheet_paths, unique_ids = build_blind_review(
        baseline_rows, proposed_rows, img_map, img_dir, args.out_dir / "blind_review", blind_seed=args.baseline_seed
    )
    scene_map, near_pairs = assign_scene_groups(unique_ids, img_ids, img_embs, img_map, img_dir)
    print(f"[Scenes] Unique selected images={len(unique_ids)}, distinct scenes={len(set(scene_map.values()))}, near-dup pairs={len(near_pairs)}")

    raw_payload = {
        "pool": "coco-val2017-v1",
        "pool_size": len(img_ids),
        "k": args.k,
        "top_m": args.top_m,
        "baseline_seed": args.baseline_seed,
        "baseline_metadata_pool_hits": meta_total,
        "overlap_image_ids": sorted(overlap),
        "scene_map": {str(k): v for k, v in scene_map.items()},
        "near_duplicate_pairs": near_pairs,
        "baseline": baseline_rows,
        "proposed": proposed_rows,
    }
    raw_path = args.out_dir / "candidates_raw.json"
    raw_path.write_text(json.dumps(raw_payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[Done] Raw candidates -> {raw_path}")
    print(f"[Done] Blind review CSV -> {csv_path}")
    print(f"[Done] Contact sheets ({len(sheet_paths)}): {sheet_paths}")


if __name__ == "__main__":
    main()
