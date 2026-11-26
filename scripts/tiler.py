"""Shapely geometrilerinden PMTiles (MVT, gzip) arşivi üreten küçük, bağımlılığı az karolayıcı.

Prototip ölçeği (binlerce poligon) için yazıldı. Ülke ölçeğinde (≈ 50 bin poligon, z0–14)
tippecanoe önerilir; çıktı biçimi aynıdır, istemci değişmez.

Yöntem: WGS84 → Web Mercator; her zoom için ≈ 1 piksel toleransla sadeleştirme (preserve_topology);
her karo için tampon (64/4096) ile kırpma; mapbox_vector_tile ile kodlama (extent 4096); gzip.
"""
import gzip
import math

import mapbox_vector_tile
import numpy as np
import shapely
from mapbox_vector_tile.encoder import on_invalid_geometry_make_valid
from pmtiles.tile import Compression, TileType, zxy_to_tileid
from pmtiles.writer import Writer
from shapely.geometry import box

R = 6378137.0
W = math.pi * R  # mercator yarı genişliği (m)
EXTENT = 4096
BUFFER = 64


def to_merc(g):
    def f(c):
        x = np.radians(c[:, 0]) * R
        lat = np.clip(c[:, 1], -85.05112878, 85.05112878)
        y = R * np.log(np.tan(np.pi / 4 + np.radians(lat) / 2))
        return np.column_stack([x, y])
    return shapely.transform(g, f)


def tile_bounds(z, x, y):
    size = 2 * W / (1 << z)
    minx = -W + x * size
    maxy = W - y * size
    return minx, maxy - size, minx + size, maxy


def tile_range(bounds, z):
    size = 2 * W / (1 << z)
    n = (1 << z) - 1
    x0 = max(0, min(n, int((bounds[0] + W) // size)))
    x1 = max(0, min(n, int((bounds[2] + W) // size)))
    y0 = max(0, min(n, int((W - bounds[3]) // size)))
    y1 = max(0, min(n, int((W - bounds[1]) // size)))
    return x0, x1, y0, y1


def write_pmtiles(path, layers, minzoom=5, maxzoom=14, attribution="", name=""):
    """layers: {katman_adı: [(lonlat_geometry, props_dict, int_id), ...]}"""
    merc = {ln: [(to_merc(g), p, i) for g, p, i in feats] for ln, feats in layers.items()}
    allgeom = shapely.union_all([g for feats in layers.values() for g, _, _ in feats]).bounds
    tiles = {}
    stats = {}
    for z in range(minzoom, maxzoom + 1):
        size = 2 * W / (1 << z)
        tol = size / EXTENT  # ≈ 1 piksel
        buf = size * BUFFER / EXTENT
        per_tile = {}
        for ln, feats in merc.items():
            for g, p, i in feats:
                gs = g.simplify(tol, preserve_topology=True)
                if gs.is_empty:
                    continue
                x0, x1, y0, y1 = tile_range(gs.bounds, z)
                for x in range(x0, x1 + 1):
                    for y in range(y0, y1 + 1):
                        tb = tile_bounds(z, x, y)
                        clip = gs.intersection(box(tb[0] - buf, tb[1] - buf, tb[2] + buf, tb[3] + buf))
                        if clip.is_empty or clip.area == 0:
                            continue
                        per_tile.setdefault((x, y), {}).setdefault(ln, []).append(
                            {"geometry": clip, "properties": p, "id": i})
        for (x, y), lyr in per_tile.items():
            tb = tile_bounds(z, x, y)
            data = mapbox_vector_tile.encode(
                [{"name": ln, "features": fs} for ln, fs in lyr.items()],
                default_options={"quantize_bounds": tb, "extents": EXTENT,
                                 "on_invalid_geometry": on_invalid_geometry_make_valid})
            tiles[zxy_to_tileid(z, x, y)] = gzip.compress(data, mtime=0)
        stats[z] = len(per_tile)

    with open(path, "wb") as f:
        wr = Writer(f)
        for tid in sorted(tiles):
            wr.write_tile(tid, tiles[tid])
        cx, cy = (allgeom[0] + allgeom[2]) / 2, (allgeom[1] + allgeom[3]) / 2
        e7 = lambda v: int(round(v * 1e7))
        wr.finalize(
            {"tile_type": TileType.MVT, "tile_compression": Compression.GZIP, "min_zoom": minzoom, "max_zoom": maxzoom,
             "min_lon_e7": e7(allgeom[0]), "min_lat_e7": e7(allgeom[1]), "max_lon_e7": e7(allgeom[2]),
             "max_lat_e7": e7(allgeom[3]), "center_zoom": minzoom + 3, "center_lon_e7": e7(cx), "center_lat_e7": e7(cy)},
            {"name": name, "attribution": attribution, "format": "pbf",
             "vector_layers": [{"id": ln, "fields": {k: "String" for k in (feats[0][1] if feats else {})},
                                "minzoom": minzoom, "maxzoom": maxzoom} for ln, feats in layers.items()]})
    return stats, sum(len(v) for v in tiles.values())
