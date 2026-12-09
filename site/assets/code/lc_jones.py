#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""TechWiz LCD 3D 指向矢 → 液晶相位分布 → 斜入射琼斯效率（通用脚本）

读取 TechWiz LCD 3D v16 的工程输出，自动找"最优电压"，输出该电压下的液晶相位
（延迟量）分布，并用分片琼斯矩阵（sliced / extended Jones）近似计算斜入射衍射效率。

支持的输入文件
--------------
    <root>/*.mesh                        三维网格节点坐标（float64，记录内错位）
    <root>/<Proj>/LC/<Proj>_VOLT.dat     电压扫描外层容器（帧索引 + 电压表）
    <root>/<Proj>/LC/<Proj>_VOLT_dat/*.dat   各电压的指向矢场帧
    <root>/<Proj>/OPTICS/_INFO/trn.in    光学设置（波长、LC 的 ne/no）
    <root>/<Proj>/OPTICS/*_Trans-Volt.grp   透过率-电压曲线（定"最优电压"）
    <root>/*.str                         层结构（厚度/材料）

格式陷阱（本脚本已处理，务必保留）
----------------------------------
1. .mesh 节点表是 76 字节定长记录，坐标是 float64，且在记录内错位 +15/+23/+31；
   同一文件里有多段 76 字节结构都带同样 3 字节魔数，必须取"最长魔数连续串"，
   否则会读到只有 1/10 节点的错误表（本工程：错表 1478，真表 16048）。
2. .crs 坐标是 float32，.mesh 是 float64，不能共用一套扫描逻辑。
3. .dat 帧 = 24 字节头 + N×7 float32；外层容器是另一套结构，先用 is_dat_container 分辨。
4. 非液晶节点（|n|=0）的 Ex/Ey/Ez 是占位异常值，电场统计前必须按 |n|>0.5 过滤。
5. 坐标单位是米，×1e6 才是 µm。
6. 指向矢 n 与 −n 等价：逐层插值/平均前必须做符号对齐，否则相位会算错。
7. 负电压帧名把符号写进"整数段"和"小数段"两处：−0.099 V → "00.-099[V]_…"，
   −1.099 V → "-01.-099[V]_…"。直接 float() 读不出来，必须拆两段再拼（voltage_from_name）。
8. 外层容器 *_VOLT.dat 会过期：后来的扫描会把它覆盖（本工程容器只剩 0…5 V 正电压，
   实际跑的却是 0…−5 V，负电压帧只躺在 _VOLT_dat/ 里）。所以帧表必须以磁盘为准补全，
   容器只负责给电压标签；容器里登记了但文件不存在的条目直接丢弃。
9. 帧目录里可能混着两套网格的帧（本工程：81 帧 5540 节点 + 120 帧 5757 节点的旧输出），
   节点数对不上会直接索引越界。按节点数分组，只保留容器认得、且最新的那一套。

用法（零配置：把本文件丢到工程的 <Proj>/ 目录，与 OPTICS、LC 同级）
------------------------------------------------------------------
    python lc_jones.py            # 自动找 .mesh / LC / OPTICS，出全套结果
    python lc_jones.py --voltage trn --trn-step 0.1
    python lc_jones.py --wl 532 --polarizer 90:0
    python lc_jones.py --voltage-side neg      # 只取负电压帧（默认按 T(V) 曲线自动判定）

放在别的目录也行，用 --root 指工程根目录：
    python lc_jones.py --root "E:/…/tec3d/<工程根目录>"
    python lc_jones.py --root … --mode 2d --nx 81 --ny 81

输出默认写到「脚本所在目录/analysis」。

与 PB/Practice/scripts 的口径对齐：切片琼斯级联 J=Π R(φ)diag(e^{-iδ/2},e^{+iδ/2})R(-φ)、
斜入射用光程因子 1/cosβ、Fourier 投影前扣掉入射 Bloch 相位（见
plot_layer_count_oblique_diffraction_rgb.py 的 sliced_jones_envelope）。

输出（只有透过率相关，没有别的）
--------------------------------
    T_angle.png   整器件 T(θ) @ 正入射峰值电压（左上角标电压）
    T_angle.csv        同上数据：theta, T_device, T_lc_layer
    T_volt.png 整器件 T(V)
    eta_volt.png                  各级衍射效率 vs 电压
    eta_volt.csv               各级 η（eta_pol_* 液晶层 / eta_dev_* 整器件）
    angle_sweeps/                           每个电压一张：XX.XV.png + XX.XV.csv
    diffraction_spots.png      远场衍射光斑（黑底 + 热色标 + 噪点，光斑亮度 = 各级效率）
    diffraction_orders.csv     各级方向与效率（画光斑用的同一份数据）
    spots_oblique/             不同入射角一张：±40° 步长 5°（--no-spots-oblique 关闭）
    spots_voltage/             不同电压一张（--no-spots-per-voltage 关闭）

模型边界：近轴分片琼斯 + 局部有效折射率近似，不含菲涅尔反射、吸收、严格斜入射
横场投影与 RCWA 级模式耦合。结果应表述为"琼斯近似预测"。
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
import struct
import sys
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

try:  # 作图可选：没有 matplotlib 时仍产出 CSV/JSON
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager, ticker

    HAVE_MPL = True
except Exception:  # noqa: BLE001
    HAVE_MPL = False

# ============================================================ 常量
DAT_HEADER = 24
MESH_REC = 76
LC_THRESHOLD = 0.5
FIELD_NAMES = ("potential", "nx", "ny", "nz", "Ex", "Ey", "Ez")
INCIDENT = {
    "lcp": np.array([1.0, +1.0j]) / math.sqrt(2),
    "rcp": np.array([1.0, -1.0j]) / math.sqrt(2),
    "x": np.array([1.0, 0.0]),
    "y": np.array([0.0, 1.0]),
    "d": np.array([1.0, 1.0]) / math.sqrt(2),      # +45°
    "a": np.array([1.0, -1.0]) / math.sqrt(2),     # -45°
}


# ============================================================ 二进制格式解析
_MESH_NODE_CACHE: dict = {}


def parse_mesh_nodes(path, expect_n: int | None = None) -> dict:
    """解析 .mesh 三维节点表 → x_um / y_um / z_um（µm）。"""
    key = (str(Path(path).resolve()), expect_n)
    if key in _MESH_NODE_CACHE:
        return _MESH_NODE_CACHE[key]
    data = Path(path).read_bytes()
    n = len(data)
    a = np.frombuffer(data, dtype=np.uint8)
    is_m = np.zeros(n, dtype=bool)
    is_m[: n - 2] = (a[:-2] == 0x40) & (a[1:-1] == 0x8F) & (a[2:] == 0x40)

    span = n - 40 * MESH_REC
    if span <= 0:
        cand = np.array([], dtype=int)
    else:                       # 用对齐切片代替 np.roll：不拷贝整块，快一个量级
        acc = np.ones(span, dtype=bool)
        for k in range(40):
            acc &= is_m[k * MESH_REC: k * MESH_REC + span]
        cand = np.flatnonzero(acc)

    runs: list[tuple[int, int]] = []
    covered = -1                                # 已被前面长串覆盖到的位置
    for o in cand:                              # cand 已升序
        o = int(o)
        if o < covered:                         # 落在已知长串内部（+8/+76 偏移造成的重复）
            continue
        k = 40
        while o + k * MESH_REC + 3 <= n and is_m[o + k * MESH_REC]:
            k += 1
        runs.append((o, k))
        covered = o + k * MESH_REC
    if not runs:
        raise ValueError(f"{path}: 未找到 .mesh 节点表（魔数连续串）")

    if expect_n is not None:
        exact = [r for r in runs if r[1] == expect_n]
        if not exact:
            raise ValueError(f"{path}: 节点表长度 {max(r[1] for r in runs)} ≠ .dat 的 {expect_n}，"
                             f"两者可能不是同一次网格划分")
        runs = exact

    off, cnt = max(runs, key=lambda r: r[1])
    rec = np.frombuffer(data[off: off + cnt * MESH_REC], dtype=np.uint8).reshape(cnt, MESH_REC)
    xyz = np.empty((cnt, 3))
    for j, o in enumerate((15, 23, 31)):
        xyz[:, j] = np.frombuffer(rec[:, o:o + 8].tobytes(), dtype="<f8")
    out = {"x_um": xyz[:, 0] * 1e6, "y_um": xyz[:, 1] * 1e6, "z_um": xyz[:, 2] * 1e6,
           "n_node": cnt, "offset": off, "xyz_um": xyz * 1e6}
    _MESH_NODE_CACHE[key] = out
    return out


def is_dat_container(path) -> bool:
    """.dat 是否为"外层容器"（取值/时间扫描的索引文件）。"""
    data = Path(path).read_bytes()
    if len(data) < DAT_HEADER:
        return False
    if struct.unpack_from("<H", data, 4)[0] == 1:
        return True
    n = struct.unpack_from("<I", data, DAT_HEADER - 4)[0]
    return n == 0 or len(data) != DAT_HEADER + 28 * n


def parse_dat_container(path) -> dict:
    """.dat 外层容器 → 帧表 [(volt, time, filename), ...]。"""
    data = Path(path).read_bytes()
    header16 = struct.unpack_from("<10H", data, 0)
    n_frame = struct.unpack_from("<H", data, 20)[0]
    off, frames = 22, []
    for _ in range(n_frame):
        if off + 10 > len(data):
            break
        volt, t = struct.unpack_from("<ff", data, off)
        ln = struct.unpack_from("<H", data, off + 8)[0]
        name = data[off + 10: off + 10 + ln].split(b"\x00")[0].decode("latin-1")
        frames.append({"volt": float(volt), "time": float(t), "name": name})
        off += 10 + ln
    return {"header16": header16, "n_frame": n_frame, "frames": frames,
            "kind": "VOLT" if header16[6] == 1 else "TIME"}


def parse_dat_frame(path) -> dict:
    """.dat 场帧 → N×7 列 (potential, nx, ny, nz, Ex, Ey, Ez)。"""
    data = Path(path).read_bytes()
    n = struct.unpack_from("<I", data, DAT_HEADER - 4)[0]
    expect = DAT_HEADER + 28 * n
    if len(data) != expect:
        raise ValueError(f"{path}: 不是标准场帧（{len(data)} B ≠ {expect} B）")
    cols = np.frombuffer(data[DAT_HEADER:expect], dtype="<f4").reshape(n, 7).astype(float)
    return {"n_node": n, "cols": cols, "field_names": FIELD_NAMES,
            "lc_mask": np.linalg.norm(cols[:, 1:4], axis=1) > LC_THRESHOLD}


def parse_str(path) -> list[dict]:
    """解析 .str 的 ZONE 块 → [{NAME, MATERIAL, MAT_TYPE, THICKNESS(m)}, ...]。"""
    lines = Path(path).read_text(encoding="latin-1", errors="replace").splitlines()
    zones, cur, depth = [], None, 0
    for ln in lines:
        s = ln.strip()
        if s == "ZONE":
            cur = {}
            continue
        if cur is None:
            continue
        if s == "{":
            depth += 1
            continue
        if s == "}":
            if cur:
                zones.append(cur)
            cur = None
            continue
        for key in ("NAME", "MATERIAL", "MAT_TYPE"):
            if s.startswith(key) and key not in cur:
                cur[key] = s[len(key):].strip().strip('"')
        if s.startswith("THICKNESS") and "THICKNESS" not in cur:
            try:
                cur["THICKNESS"] = float(s.split(None, 1)[1].split()[0])
            except (ValueError, IndexError):
                cur["THICKNESS"] = 0.0
    return zones


def parse_optics_info(path) -> dict:
    """从 OPTICS/_INFO/trn.in 取波长与液晶 ne/no。"""
    txt = Path(path).read_bytes().decode("latin-1", errors="replace")
    out: dict = {}
    m = re.search(r"WAVELENGTH\s+1\s+([0-9.]+)", txt)
    if m:
        out["wavelength_nm"] = float(m.group(1))
    for mm in re.finditer(r"NAME\s+\"([^\"]+)\"\s*\n\s*MATNAME\s+\"([^\"]+)\"\s*\n"
                          r"\s*LAYERTYPE\s+\d+\s*\n\s*MATTYPE\s+1\s*\n", txt):
        seg = txt[mm.end(): mm.end() + 900]
        nums = re.search(r"5\.50000000e\+002\s+([-0-9.eE+]+)\s+([-0-9.eE+]+)\s+([-0-9.eE+]+)", seg)
        if nums:
            out["lc_name"] = mm.group(2)
            out["ne"], out["no"] = float(nums.group(1)), float(nums.group(2))
    return out


def parse_trans_volt_grp(path) -> dict:
    """解析 TechWiz 透过率-电压 .grp（文本）。"""
    volts, trans = [], []
    for ln in Path(path).read_text(encoding="latin-1", errors="replace").splitlines():
        p = ln.split()
        if len(p) == 2:
            try:
                volts.append(float(p[0]))
                trans.append(float(p[1]))
            except ValueError:
                continue
    return {"voltage": np.array(volts), "transmittance": np.array(trans)}


# ============================================================ 电压帧识别（负电压）
_FRAME_NAME_RE = re.compile(r"([+-]?\d+)\s*\.\s*([+-]?\d+)\s*\[\s*V\s*\]", re.I)


def voltage_from_name(name) -> float | None:
    """从 TechWiz 帧文件名里解出电压（V），负电压同样识别。

    TechWiz 只把符号写在文件名里，而且整数段、小数段各写一次：
        0.000 V  →  "00.000[V]_300.000[ms].dat"
       −0.099 V  →  "00.-099[V]_300.000[ms].dat"
       −1.099 V  →  "-01.-099[V]_300.000[ms].dat"
    所以先拆两段取绝对值相加，再看哪一段带负号。
    """
    if not name:
        return None
    m = _FRAME_NAME_RE.search(Path(str(name)).name)
    if m is None:
        return None
    ip, fp = m.group(1), m.group(2)
    neg = ip.lstrip().startswith("-") or fp.lstrip().startswith("-")
    mag = abs(int(ip)) + abs(int(fp)) / (10.0 ** len(fp.lstrip("+-")))
    return -mag if neg else mag


def scan_frame_files(frame_dir) -> list[dict]:
    """列出帧目录里真实存在的帧，电压从文件名解出（磁盘是唯一可信来源）。

    顺带记下每帧的节点数与修改时间：同一目录里可能躺着两套网格的输出
    （本工程就混着 5540 节点和 5757 节点两批），混用会直接算错/崩掉。
    """
    out = []
    d = Path(frame_dir)
    if not d.is_dir():
        return out
    for p in sorted(d.glob("*.dat")):
        v = voltage_from_name(p.name)
        if v is None:
            continue
        try:
            with p.open("rb") as fh:
                head = fh.read(DAT_HEADER)
            n_node = int(struct.unpack_from("<I", head, DAT_HEADER - 4)[0])
            mtime = float(p.stat().st_mtime)
        except OSError:
            continue
        out.append({"volt": float(v), "name": p.name, "path": p,
                    "n_node": n_node, "mtime": mtime})
    out.sort(key=lambda f: f["volt"])
    return out


def keep_consistent(frames, container_frames=()) -> tuple[list[dict], dict]:
    """只保留一套网格的帧。

    帧目录里常混着不同次仿真的输出（网格节点数不同）；网格只按一套建，混用会在
    LcGrid.director 里索引越界。挑选规则：命中外层容器登记的帧越多越优先，
    其次取最新的一组；备选组会被丢弃并报告，不会悄悄混进来。
    """
    if not frames:
        return frames, {}
    groups: dict[int, list[dict]] = {}
    for f in frames:
        groups.setdefault(int(f.get("n_node", -1)), []).append(f)
    if len(groups) == 1:
        return frames, {}
    names = {c["name"] for c in container_frames}

    def score(item):
        n, lst = item
        hits = sum(1 for f in lst if f["name"] in names)
        newest = max(float(f.get("mtime", 0.0)) for f in lst)
        return (hits, newest, n)

    n_best, best = max(groups.items(), key=score)
    dropped = {n: len(lst) for n, lst in groups.items() if n != n_best}
    return best, {"kept": n_best, "dropped": dropped}


def _nearest_frame(frames, volt: float, tol: float | None = None):
    """在帧表里按电压就近取一帧；tol 给定时超差返回 None。"""
    if not frames:
        return None
    k = int(np.argmin([abs(f["volt"] - volt) for f in frames]))
    best = frames[k]
    if tol is not None and abs(best["volt"] - volt) > tol:
        return None
    return best


def merge_frames(container_frames, disk_frames, tol=0.006) -> list[dict]:
    """容器登记 + 磁盘实有 → 统一帧表（电压升序）。

    容器可能被后来的扫描覆盖，也可能登记了没算完的帧，所以：
      * 容器条目 → 只有文件确实存在（或磁盘上有同电压的帧）才保留，电压标签用容器的；
      * 磁盘上多出来的帧（典型：容器丢掉的负电压帧）按文件名电压补进来。
    """
    by_name = {d["name"]: d for d in disk_frames}
    by_volt = sorted(disk_frames, key=lambda d: d["volt"])
    frames, used = [], set()
    for cf in container_frames:
        d = by_name.get(cf["name"])
        if d is None:
            d = _nearest_frame(by_volt, float(cf["volt"]), tol=tol)
        if d is None or d["name"] in used:
            continue
        used.add(d["name"])
        frames.append({"volt": float(cf["volt"]), "file_volt": float(d["volt"]),
                       "name": d["name"], "path": d["path"], "source": "container"})
    for d in by_volt:
        if d["name"] in used:
            continue
        used.add(d["name"])
        frames.append({"volt": float(d["volt"]), "file_volt": float(d["volt"]),
                       "name": d["name"], "path": d["path"], "source": "disk"})
    frames.sort(key=lambda f: f["volt"])
    return frames


def frame_step(frames) -> float:
    """帧电压的中位步长（用于判断"就近取帧"偏了多少）。"""
    v = np.array(sorted({round(float(f["volt"]), 6) for f in frames}))
    if v.size < 2:
        return 0.1
    d = np.diff(v)
    d = d[d > 1e-9]
    return float(np.median(d)) if d.size else 0.1


def pick_side(frames, side: str, trn_volts=None) -> list[dict]:
    """只保留一侧电压的帧（负电压工程默认整条扫描都是负的）。

    side="auto" 时按 TechWiz 的 T(V) 曲线定：曲线全在负半轴 → 留 0 与负电压帧，
    全在正半轴 → 留 0 与正电压帧；曲线跨零或没有曲线 → 全留。
    筛完不足 2 帧则原样返回，避免把工程筛空。
    """
    if not frames or side == "all":
        return frames
    if side == "auto":
        if trn_volts is not None and len(trn_volts) >= 2:
            if float(np.max(trn_volts)) <= 1e-9:
                side = "neg"
            elif float(np.min(trn_volts)) >= -1e-9:
                side = "pos"
            else:
                return frames
        else:
            return frames
    if side == "neg":
        sel = [f for f in frames if float(f["volt"]) <= 1e-9]
    elif side == "pos":
        sel = [f for f in frames if float(f["volt"]) >= -1e-9]
    else:
        return frames
    return sel if len(sel) >= 2 else frames


# ============================================================ 工程定位
@dataclass
class Project:
    root: Path
    name: str
    mesh: Path
    volt_container: Path
    frame_dir: Path
    str_file: Path | None = None
    optics_info: Path | None = None
    trans_grp: Path | None = None
    lc_params: dict = field(default_factory=dict)
    frames: list = field(default_factory=list)
    container_frames: list = field(default_factory=list)
    disk_frames: list = field(default_factory=list)
    frame_groups: dict = field(default_factory=dict)
    frame_step: float = 0.1


def _find_trans_grp(optics: Path):
    """在 OPTICS 目录里找"透过率-电压"曲线文件（*Trans-Volt.grp，或任何含
    Voltage/Transmittance 两列的 .grp，例如 T.grp）。"""
    if not optics.is_dir():
        return None
    hits = sorted(optics.glob("*Trans-Volt.grp"))
    if hits:
        return hits[0]
    for f in sorted(optics.glob("*.grp")):
        try:
            head = f.read_text(encoding="latin-1", errors="replace").splitlines()[:5]
        except OSError:
            continue
        txt = " ".join(head)
        if "Voltage" in txt and "Transmittance" in txt:
            return f
    return None


def autodetect(start: Path | None = None):
    """从脚本所在目录往上找 TechWiz 工程。

    返回 (root, proj_dir)；找不到返回 (None, None)。
    支持两种放置方式：
      * 脚本放在 <root>/<Proj>/ 下（与 OPTICS、LC 同级）—— 推荐
      * 脚本放在 <root>/ 下（<Proj>/ 在其子目录里）
    """
    start = Path(start) if start is not None else Path(__file__).resolve().parent
    for d in [start] + list(start.parents)[:5]:
        lc = d / "LC"
        if lc.is_dir():
            hits = sorted(lc.glob("*_VOLT.dat")) + sorted(lc.glob("*VOLT*.dat"))
            if hits:
                for up in [d] + list(d.parents)[:3]:
                    if list(up.glob("*.mesh")) or (up / "MESH").is_dir():
                        return up, d
                return d.parent, d
        hits = sorted(d.glob("*/LC/*_VOLT.dat"))
        if hits:
            return d, hits[0].parents[1]
    return None, None


def locate(root: Path | None = None, proj: str | None = None,
           mesh: str | None = None, proj_dir: Path | None = None) -> Project:
    """定位工程输入文件；root 给 None 时按脚本位置自动探测。"""
    if root is None:
        root, proj_dir = autodetect()
        if root is None:
            raise FileNotFoundError(
                "没找到 TechWiz 工程：请把脚本放到 <Proj>/（与 OPTICS 同级）或用 --root 指定")
    root = Path(root)

    # --- 电压扫描容器（同时确定工程目录）
    cands = sorted(root.glob("*/*/LC/*_VOLT.dat")) or sorted(root.glob("*/LC/*_VOLT.dat"))
    if not cands and proj_dir is not None:
        cands = sorted(Path(proj_dir).glob("LC/*_VOLT.dat"))
    if not cands:
        raise FileNotFoundError(f"{root}: 未找到 *_VOLT.dat（电压扫描容器）")
    if proj_dir is not None:
        want = Path(proj_dir).resolve()
        sel = [c for c in cands if c.parents[1].resolve() == want]
        cands = sel or cands
    if proj:
        sel = [c for c in cands
               if c.parents[1].name.lower() == proj.lower()
               or c.name.lower().startswith(proj.lower() + "_")]
        cands = sel or cands
    container = cands[0]
    name = container.name[: -len("_VOLT.dat")]
    pdir = container.parents[1]

    # --- 网格：先看 root 与其下一层，再在 root 里找（含 MESH/ 子目录）
    meshes = sorted(root.glob("*.mesh")) + sorted(root.glob("*/*.mesh"))
    if mesh:
        mp = Path(mesh) if Path(mesh).is_absolute() else root / mesh
        meshes = [mp] + [m for m in meshes if m.resolve() != mp.resolve()]
    if not meshes:
        meshes = sorted(root.rglob("*.mesh"))
    if not meshes:
        raise FileNotFoundError(f"{root}: 未找到 .mesh")

    # --- 结构文件 .str
    str_files = (sorted(root.glob("*.str")) + sorted(root.glob("*/*.str"))
                 + sorted(root.glob("MESH/*.str")) + sorted(root.glob("*/MESH/*.str")))
    if not str_files:
        str_files = sorted(root.rglob("*.str"))

    optics = pdir / "OPTICS"
    optics_info = optics / "_INFO" / "trn.in"
    p = Project(root=root, name=name, mesh=meshes[0], volt_container=container,
                frame_dir=container.parent / f"{name}_VOLT_dat",
                str_file=str_files[0] if str_files else None,
                optics_info=optics_info if optics_info.is_file() else None,
                trans_grp=_find_trans_grp(optics))
    if p.optics_info:
        p.lc_params.update(parse_optics_info(p.optics_info))
    p.lc_params.setdefault("wavelength_nm", 550.0)
    p.lc_params.setdefault("ne", 1.5977)
    p.lc_params.setdefault("no", 1.4937)
    p.container_frames = parse_dat_container(p.volt_container)["frames"]
    p.disk_frames = scan_frame_files(p.frame_dir)          # 磁盘才是真值（含负电压帧）
    p.disk_frames, p.frame_groups = keep_consistent(p.disk_frames, p.container_frames)
    p.frames = merge_frames(p.container_frames, p.disk_frames)
    p.frame_step = frame_step(p.frames)
    return p


def probe_frame(proj: Project) -> Path:
    """节点/液晶掩膜探测用的帧：取离 0 V 最近的一帧（负电压扫描下别再拿首帧）。"""
    fr = min(proj.frames, key=lambda f: abs(float(f["volt"]))) if proj.frames else None
    if fr is None:
        raise FileNotFoundError(f"{proj.frame_dir}: 没有可用的电压帧")
    return frame_path(proj, float(fr["volt"]))


def frame_path(proj: Project, volt: float) -> Path:
    """按电压挑帧文件（负电压同样支持）。

    先按帧表的电压就近取，再回退到直接扫目录；容器里那些"登记了但没算完"的帧
    不会再被漏掉，也不会再按索引乱配（旧写法的 sorted(glob)[k] 会把 −2.3 V 帧
    当成 +1.2 V 用）。
    """
    frames = proj.frames or scan_frame_files(proj.frame_dir)
    best = _nearest_frame(frames, float(volt))
    if best is not None:
        p = Path(best.get("path") or (proj.frame_dir / best["name"]))
        if p.is_file():
            dv = abs(float(best["volt"]) - float(volt))
            step = proj.frame_step or frame_step(frames)
            if dv > 1.5 * step + 1e-9:
                print(f"  [警告] 请求 {volt:+.3f} V，实取最近的帧 {best['volt']:+.3f} V"
                      f"（{best['name']}），差值 {dv:.3f} V", file=sys.stderr)
            return p
    raise FileNotFoundError(f"{proj.frame_dir}: 找不到 {volt:+.3f} V 附近的帧")


# ============================================================ 液晶场与网格化
class LcGrid:
    """把每一 z 层的指向矢插值到规则网格；权重只算一次，可复用到所有电压帧。"""

    def __init__(self, nodes, lc_mask, period, level_tol=0.06, k_nn=8, power=2.0):
        self.x, self.y, self.z = nodes["x_um"], nodes["y_um"], nodes["z_um"]
        # 网格原点不一定在 (0,0)：有的工程边界上带 −1.75 µm 的光晕节点，
        # 不平移到 0 起，周期取距离时会出现负的距离、边界处插值全错。
        self.x0, self.y0 = float(self.x.min()), float(self.y.min())
        self.x = self.x - self.x0
        self.y = self.y - self.y0
        self.period = tuple(period)
        keep = (self.x < period[0] - 1e-6) & (self.y < period[1] - 1e-6)
        self.lc = lc_mask & keep
        self.zl = np.round(self.z, 3)
        self.levels, self.counts = self._levels(level_tol)
        self.thickness = float(self.levels[-1] - self.levels[0])
        self.k_nn, self.power = k_nn, power
        self._cache: dict = {}

    def _levels(self, tol):
        zs = np.round(self.z[self.lc], 3)
        uniq, counts = np.unique(zs, return_counts=True)
        groups: list[list[float]] = []
        for v, c in zip(uniq, counts):
            if not groups or v - groups[-1][-1] > 0.1:
                groups.append([v])
            else:
                groups[-1].append(v)
        need = 0.05 * counts.max()
        levels, ncount = [], []
        for g in groups:
            m = np.isin(zs, g)
            if m.sum() >= need:
                levels.append(float(zs[m].mean()))
                ncount.append(int(m.sum()))
        # 只保留连续的一段（防止顶部/底部的单点杂散层）
        return levels, ncount

    def _weights(self, grid_xy, level):
        """预先算某一层的 k 近邻周期距离与 IDW 权重。"""
        Lx, Ly = self.period
        sel = self.lc & (np.abs(self.zl - level) <= 0.06)
        sx, sy = self.x[sel], self.y[sel]
        px, py = grid_xy
        d = np.empty((px.size, sx.size))
        for i in range(px.size):
            dx = np.abs(px[i] - sx)
            dy = np.abs(py[i] - sy)
            d[i] = np.hypot(np.minimum(dx, Lx - dx), np.minimum(dy, Ly - dy))
        k = min(self.k_nn, d.shape[1])
        idx = np.argpartition(d, k - 1, axis=1)[:, :k]
        dd = np.take_along_axis(d, idx, axis=1)
        w = 1.0 / np.maximum(dd, 1e-6) ** self.power
        w /= w.sum(axis=1, keepdims=True)
        return idx, w, sel

    def prepare(self, nx, ny):
        """预计算 (nx, ny) 网格在所有层上的插值权重。"""
        Lx, Ly = self.period
        xs = (np.arange(nx) + 0.5) * Lx / nx
        ys = (np.arange(ny) + 0.5) * Ly / ny
        gx, gy = np.meshgrid(xs, ys)
        gxy = (gx.ravel(), gy.ravel())
        self.nx, self.ny, self.xs, self.ys = nx, ny, xs, ys
        for li, lev in enumerate(self.levels):
            self._cache[li] = self._weights(gxy, lev)
        return self

    def director(self, nvec_all):
        """给定全体节点指向矢 (N,3)，返回 (nz, ny, nx, 3) 的逐层单位指向矢。"""
        if nvec_all.shape[0] != self.lc.size:
            raise ValueError(
                f"帧节点数 {nvec_all.shape[0]} ≠ 网格节点数 {self.lc.size}："
                f"这一帧来自另一套网格（不同次仿真的 .dat 混在一起了），不能混用")
        out = np.empty((len(self.levels), self.ny * self.nx, 3))
        for li in range(len(self.levels)):
            idx, w, sel = self._cache[li]
            out[li] = np.einsum("ij,ijk->ik", w, nvec_all[sel][idx])
        out /= np.maximum(np.linalg.norm(out, axis=2, keepdims=True), 1e-12)
        out = out.reshape(len(self.levels), self.ny, self.nx, 3)
        for li in range(1, len(self.levels)):        # n 与 −n 等价 → 逐层对齐符号
            flip = (out[li] * out[li - 1]).sum(axis=-1) < 0
            out[li][flip] *= -1.0
        return out


def band_average(dirs: np.ndarray, lo=0.15, hi=0.85) -> np.ndarray:
    """把 (nz, ny, nx, 3) 在 y 中部区间做矢量平均 → (nz, nx, 3)。"""
    ny = dirs.shape[1]
    j0, j1 = int(lo * ny), max(int(hi * ny), int(lo * ny) + 1)
    v = dirs[:, j0:j1].mean(axis=1)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def director_slices(dirs: np.ndarray, levels: list[float], subdiv: int = 3):
    """把逐层指向矢细分成等厚薄片 → (z_centers, dz[], dirs_slice).

    在相邻剖分面之间做线性插值，薄片数 = (层数−1)×subdiv，总厚度严格等于层跨度。
    """
    levels = np.asarray(levels, dtype=float)
    n = levels.size
    ns = max(1, (n - 1) * max(1, subdiv))
    z_edges = np.linspace(levels[0], levels[-1], ns + 1)
    zc = 0.5 * (z_edges[:-1] + z_edges[1:])
    dz = np.diff(z_edges)
    idx = np.clip(np.searchsorted(levels, zc, side="right") - 1, 0, n - 2)
    t = (zc - levels[idx]) / np.maximum(levels[idx + 1] - levels[idx], 1e-12)
    t = t.reshape((ns,) + (1,) * (dirs.ndim - 1))
    v = (1.0 - t) * dirs[idx] + t * dirs[idx + 1]
    v /= np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
    return zc, dz, v


# ============================================================ 物理模型
def effective_index(cos_alpha, ne: float, no: float):
    """波矢与光轴夹角 α 时的非常光折射率 n_e(α)。"""
    c2 = np.clip(cos_alpha, -1, 1) ** 2
    return no * ne / np.sqrt(ne ** 2 * c2 + no ** 2 * (1 - c2))


def wavevector(theta_in_deg, psi_deg, n_in, n_lc):
    """标量 Snell 近似下的液晶内单位波矢。"""
    s = np.clip(n_in * math.sin(math.radians(theta_in_deg)) / n_lc, -1 + 1e-9, 1 - 1e-9)
    beta, psi = math.asin(float(s)), math.radians(psi_deg)
    return np.array([math.sin(beta) * math.cos(psi),
                     math.sin(beta) * math.sin(psi), math.cos(beta)])


def transverse_basis(khat):
    """给定液晶内波矢，返回与它垂直的 (s, p) 单位基（s 平行界面，p 在入射面内）。"""
    z = np.array([0.0, 0.0, 1.0])
    s = np.cross(z, khat)
    ns = float(np.linalg.norm(s))
    if ns < 1e-12:                      # 正入射：s 取 x，p 取 y
        return np.array([1.0, 0.0, 0.0]), np.array([0.0, 1.0, 0.0])
    s = s / ns
    p = np.cross(s, khat)
    return s, p / np.linalg.norm(p)


def _sp_matrix(khat):
    """(s,p) 分量 → (x,y) 分量的 2×2 矩阵（只取 x,y 投影）。"""
    s, p = transverse_basis(khat)
    return np.array([[s[0], p[0]], [s[1], p[1]]])


def cascade_sp(dirs, dz, khat, ne, no, wl_um):
    """在横向基 (s,p) 里逐片级联：返回严格的幺正传播矩阵 Jsp（2×2）。

    每片：指向矢在 (s,p) 面的投影给出局部快/慢轴方位角 φ_sp，
    延迟量 δ = 2π[n_eff(α) − n_o]·dL/λ，n_eff 用指向矢与波矢夹角 α。
    因为 (s,p) 是正交基且 Jsp 是酉矩阵乘积，Jsp†Jsp = I 到机器精度。
    """
    s_hat, p_hat = transverse_basis(khat)
    Jsp = np.eye(2, dtype=complex)
    cosb = max(float(khat[2]), 1e-6)
    k0 = 2 * np.pi / wl_um
    kx, ky, kz = (float(khat[0]), float(khat[1]), float(khat[2]))
    shape = dirs.shape[1:-1]
    Jsp = np.broadcast_to(np.eye(2, dtype=complex), shape + (2, 2)).copy()
    for s in range(dirs.shape[0]):
        nvec = dirs[s]
        ns = nvec[..., 0] * s_hat[0] + nvec[..., 1] * s_hat[1] + nvec[..., 2] * s_hat[2]
        np_ = nvec[..., 0] * p_hat[0] + nvec[..., 1] * p_hat[1] + nvec[..., 2] * p_hat[2]
        c = np.clip(nvec[..., 0] * kx + nvec[..., 1] * ky + nvec[..., 2] * kz, -1, 1)
        delta = k0 * (effective_index(c, ne, no) - no) * dz[s] / cosb
        phi = np.arctan2(np_, ns)                    # 局部快慢轴在 (s,p) 内的方位
        cs, sn = np.cos(phi), np.sin(phi)
        e_hi, e_lo = np.exp(-0.5j * delta), np.exp(0.5j * delta)
        # R(φ) diag(e_hi,e_lo) R(-φ)
        a11 = e_hi * cs * cs + e_lo * sn * sn
        a12 = (e_hi - e_lo) * cs * sn
        a22 = e_hi * sn * sn + e_lo * cs * cs
        J00, J01, J10, J11 = Jsp[..., 0, 0], Jsp[..., 0, 1], Jsp[..., 1, 0], Jsp[..., 1, 1]
        Jsp = np.stack([np.stack([a11 * J00 + a12 * J10, a11 * J01 + a12 * J11], axis=-1),
                        np.stack([a12 * J00 + a22 * J10, a12 * J01 + a22 * J11], axis=-1)],
                       axis=-2)
    return Jsp


def jones_cascade(dirs, dz, khat, ne, no, wl_um):
    """返回 (x,y) 基底下的 2×2 琼斯矩阵：Jxy = M · Jsp · Mᵀ。

    M 把 (x,y) 分量投到 (s,p)，Mᵀ 再投回 (x,y)。正入射时 M=I，与老的近轴写法完全等价；
    斜入射时 MᵀM≠I 带来的强度下降就是"平面内场投影到 ⊥k 平面"的真实几何损失。
    """
    Jsp = cascade_sp(dirs, dz, khat, ne, no, wl_um)
    M = _sp_matrix(khat)
    return np.einsum("ij,...jk,lk->...il", M, Jsp, M)


def retardance(dirs, dz, khat, ne, no, wl_um):
    """逐列累积延迟量 Γ (rad)。"""
    cosb = max(float(khat[2]), 1e-6)
    k0 = 2 * np.pi / wl_um
    g = 0.0
    for s in range(dirs.shape[0]):
        c = np.clip((dirs[s] * khat).sum(axis=-1), -1, 1)
        g = g + k0 * (effective_index(c, ne, no) - no) * dz[s] / cosb
    return g


def order_amplitudes(J, e_in, n_order: int, two_d: bool):
    """出口场 → 各衍射级次复数振幅。返回 dict[m] = (Ex, Ey)（1D 时 m 为 x 级次）。"""
    E = np.einsum("...ij,j->...i", J, e_in)
    if two_d:
        ny, nx = E.shape[:2]
        spec = np.fft.fft2(E, axes=(0, 1)) / (nx * ny)
        return {m: (spec[0, m % nx, 0], spec[0, m % nx, 1])
                for m in range(-n_order, n_order + 1)}
    nx = E.shape[0]
    spec = np.fft.fft(E, axis=0) / nx
    return {m: (spec[m % nx, 0], spec[m % nx, 1])
            for m in range(-n_order, n_order + 1)}


def propagating_orders(wl_um, period_um, n_in, n_out, theta_in_deg, n_order):
    """返回可传播级次的 {m: theta_out}。"""
    s0 = n_in * math.sin(math.radians(theta_in_deg))
    out = {}
    for m in range(-n_order, n_order + 1):
        s = s0 + m * wl_um / period_um
        if abs(s) <= n_out:
            out[m] = math.degrees(math.asin(s / n_out))
    return out


# ============================================================ 偏振片
class Polarizer:
    """外部起偏/检偏器（线性，角度为相对 x 轴的度数）。

    scale 只用于和 TechWiz 的透过率曲线对标：真实偏振片自身透过率 <1，
    液晶层的琼斯模型里没有这项损耗。
    """

    def __init__(self, angle_in_deg: float, angle_out_deg: float, scale: float = 1.0):
        self.angle_in_deg = float(angle_in_deg)
        self.angle_out_deg = float(angle_out_deg)
        self.scale = float(scale)

    @property
    def label(self):
        return f"起偏 {self.angle_in_deg:g}° / 检偏 {self.angle_out_deg:g}°"

    def e_in(self):
        a = math.radians(self.angle_in_deg)
        return np.array([math.cos(a), math.sin(a)])

    def analyzer(self):
        b = math.radians(self.angle_out_deg)
        return np.array([math.cos(b), math.sin(b)])

    def project(self, ex, ey):
        """把某个级次的复振幅投影到检偏器方向 → 复振幅。"""
        a = self.analyzer()
        return a[0] * ex + a[1] * ey


# ============================================================ 主分析
class Analyzer:
    """指向矢场 → 琼斯矩阵 → （过/不过检偏器的）衍射效率与透过率。"""

    def __init__(self, proj, args, wl_nm, ne, no, period, polarizer=None):
        self.proj, self.args = proj, args
        self.wl_nm, self.wl_um = wl_nm, wl_nm / 1000.0
        self.ne, self.no = ne, no
        self.n_lc = 0.5 * (ne + no)
        self.period = period
        self.pol = polarizer
        f0 = parse_dat_frame(probe_frame(proj))
        nodes = parse_mesh_nodes(proj.mesh, expect_n=f0["n_node"])
        self.nodes = nodes
        self.grid = LcGrid(nodes, f0["lc_mask"], period,
                           k_nn=args.k_nn, power=args.power).prepare(args.nx, args.ny)
        self._dir_cache: dict = {}
        self._j_cache: dict = {}

    # -- 指向矢（按电压缓存）
    def dirs_field(self, volt):
        key = round(float(volt), 6)
        if key in self._dir_cache:
            return self._dir_cache[key]
        dat = parse_dat_frame(frame_path(self.proj, volt))
        nv = dat["cols"][:, 1:4]
        mag = np.linalg.norm(nv, axis=1)
        nvec = nv / np.maximum(mag, 1e-12)[:, None]
        d2 = self.grid.director(nvec)
        d1 = band_average(d2, *self.args.band)
        zs1, dzs1, sl1 = director_slices(d1, self.grid.levels, self.args.subdiv)
        zs2, dzs2, sl2 = director_slices(d2, self.grid.levels, self.args.subdiv)
        self._dir_cache[key] = dict(d1=d1, d2=d2, zs1=zs1, dzs1=dzs1, sl1=sl1,
                                    zs2=zs2, dzs2=dzs2, sl2=sl2)
        return self._dir_cache[key]

    # -- 琼斯矩阵（按 电压/入射角/方位 缓存）
    def jones(self, volt, theta_in=0.0, psi=None):
        psi = self.args.psi if psi is None else psi
        key = (round(float(volt), 6), round(float(theta_in), 6),
               round(float(psi), 6), self.args.mode)
        if key not in self._j_cache:
            f = self.dirs_field(volt)
            sl, dzs = ((f["sl2"], f["dzs2"]) if self.args.mode == "2d"
                       else (f["sl1"], f["dzs1"]))
            khat = wavevector(theta_in, psi, self.args.n_in, self.n_lc)
            J = jones_cascade(sl, dzs, khat, self.ne, self.no, self.wl_um)
            self._j_cache[key] = {"khat": khat, "J": J, "dirs": sl, "dz": dzs}
        return self._j_cache[key]

    def incident_state(self):
        """入射偏振态：配了偏振片就用起偏器方向，否则用 --polarization。"""
        if self.pol is not None:
            return self.pol.e_in()
        return INCIDENT[self.args.polarization]

    # -- 单个入射角的琼斯响应
    def response(self, volt, theta_in=0.0, psi=None, max_order=None):
        psi = self.args.psi if psi is None else psi
        r = self.jones(volt, theta_in, psi)
        gam = retardance(r["dirs"], r["dz"], r["khat"], self.ne, self.no, self.wl_um)
        amp = order_amplitudes(r["J"], self.incident_state(),
                               self.args.max_order if max_order is None else int(max_order),
                               self.args.mode == "2d")
        return {"khat": r["khat"], "J": r["J"], "retardance": gam, "amp": amp}

    # -- 过检偏器的总透过率（面内平均）：0 V 正交偏振片时应为 0
    def transmitted(self, volt, theta_in=0.0, pol=None):
        pol = self.pol if pol is None else pol
        if pol is None:
            return 1.0
        E = np.einsum("...ij,j->...i", self.jones(volt, theta_in)["J"], pol.e_in())
        return float(np.mean(np.abs(E @ pol.analyzer()) ** 2))

    def eta_table(self, volt, theta_in=0.0, psi=None, max_order=None):
        n_ord = self.args.max_order if max_order is None else int(max_order)
        res = self.response(volt, theta_in, psi, max_order=n_ord)
        prop = propagating_orders(self.wl_um, self.period[0], self.args.n_in,
                                  self.args.n_out, theta_in, n_ord)
        rows = []
        for m in range(-n_ord, n_ord + 1):
            ex, ey = res["amp"][m]
            eta = float(abs(ex) ** 2 + abs(ey) ** 2)           # 检偏器之前（液晶层出口）
            eta_pol = (float(abs(self.pol.project(ex, ey)) ** 2)
                       if self.pol is not None else eta)
            theta_m = prop.get(m, float("nan"))
            flux = (self.args.n_out * math.cos(math.radians(theta_m)) /
                    max(self.args.n_in * math.cos(math.radians(theta_in)), 1e-9)
                    if m in prop else 0.0)
            s3 = float(-2.0 * np.imag(ex * np.conj(ey)) / eta) if eta > 1e-12 else 0.0
            rows.append({"m": m, "eta": eta, "eta_pol": eta_pol,
                         "eta_flux": eta * flux, "eta_pol_flux": eta_pol * flux,
                         "S3": s3,
                         "eta_flip": eta * (1.0 - s3) / 2.0,
                         "eta_same": eta * (1.0 + s3) / 2.0,
                         "theta_out_deg": theta_m, "propagating": int(m in prop)})
        tot = float(sum(r["eta"] for r in rows))
        tot_pol = float(sum(r["eta_pol"] for r in rows))
        for r in rows:
            r["eta_sum_all_orders"] = tot
            r["eta_pol_sum_all_orders"] = tot_pol
        return rows, res


# ============================================================ 偏振片自动识别
def detect_polarizer(an: "Analyzer", trn: dict, angles=(0, 45, 90, 135)):
    """用 TechWiz 的 T(V) 曲线反推起偏/检偏角度组合（相关系数最大者）。"""
    step = max(1, len(an.proj.frames) // 21)
    idxs = list(range(0, len(an.proj.frames), step))
    volts = np.array([an.proj.frames[i]["volt"] for i in idxs])
    ref = np.array([trn["transmittance"][int(np.argmin(np.abs(trn["voltage"] - v)))]
                    for v in volts])
    best = None
    for a in angles:
        for b in angles:
            pol = Polarizer(a, b)
            t = np.array([an.transmitted(v, 0.0, pol) for v in volts])
            if t.std() < 1e-9 or ref.std() < 1e-15:
                continue
            r = float(np.corrcoef(t, ref)[0, 1])
            if best is None or r > best[0]:
                best = (r, pol, t)
    if best is None:
        return None
    r, pol, t = best
    pol.scale = float(ref.max() / max(t.max(), 1e-12))
    return {"polarizer": pol, "corr": r, "volts": volts, "model": t, "ref": ref}


# ============================================================ 作图
def _setup_font():
    if not HAVE_MPL:
        return
    for name in ("Microsoft YaHei", "SimHei", "DengXian", "SimSun", "DejaVu Sans"):
        try:
            font_manager.findfont(name, fallback_to_default=False)
            plt.rcParams["font.sans-serif"] = [name]
            plt.rcParams["font.family"] = "sans-serif"
            break
        except Exception:  # noqa: BLE001
            continue
    plt.rcParams["axes.unicode_minus"] = False


def _techwiz_style():
    """照 TechWiz 出图风格：白底、细黑线、点状网格、四边内向刻度、粗轴标题、图例外置。"""
    if not HAVE_MPL:
        return
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["DejaVu Sans", "Arial", "Microsoft YaHei"],
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.edgecolor": "black",
        "axes.linewidth": 1.0,
        "axes.labelsize": 15,
        "axes.labelweight": "bold",
        "xtick.labelsize": 11,
        "ytick.labelsize": 11,
        "xtick.direction": "in",
        "ytick.direction": "in",
        "xtick.top": True,
        "ytick.right": True,
        "xtick.major.size": 5,
        "ytick.major.size": 5,
        "grid.linestyle": ":",
        "grid.color": "0.72",
        "grid.linewidth": 0.7,
        "legend.frameon": False,
        "legend.fontsize": 11,
    })


def fig_angle_curve(path, th, t, volt, out_dir, ymax=None, figsize=(7.4, 4.8)):
    """整器件透过率 vs 入射角（TechWiz 风格，无图例，左上角标电压）。"""
    _setup_font()
    _techwiz_style()
    fig, ax = plt.subplots(figsize=figsize, constrained_layout=True)
    ax.plot(th, t, "-", lw=1.2, color="black")
    top = float(ymax) if ymax is not None else float(np.max(t))
    ax.set_ylim(0.0, top * 1.18 if top > 0 else 1.0)
    ax.set_xlim(float(th.min()), float(th.max()))
    ax.set_xticks(np.arange(np.ceil(th.min() / 10) * 10, th.max() + 1, 10))
    ax.set_xlabel("Incident angle [deg]")
    ax.set_ylabel("Transmittance [a.u.]")
    ax.yaxis.set_major_locator(ticker.MaxNLocator(nbins=11))
    ax.yaxis.set_major_formatter(ticker.FormatStrFormatter("%.2f"))
    ax.text(0.03, 0.95, f"{volt:.2f} V", transform=ax.transAxes,
            fontsize=13, fontweight="bold", va="top", ha="left")
    ax.grid(True)
    fig.savefig(out_dir / path, dpi=200)
    plt.close(fig)


def fig_total_transmittance_voltage(path, an, sweep_rows, sc, out_dir):
    """整器件总透过率 vs 电压（TechWiz 风格，无图例）。"""
    if not sweep_rows:
        return
    _setup_font()
    _techwiz_style()
    v = np.array([r["voltage_V"] for r in sweep_rows])
    t = np.array([r["T_pol"] for r in sweep_rows]) * sc
    fig, ax = plt.subplots(figsize=(9.0, 5.6), constrained_layout=True)
    ax.plot(v, t, "-", lw=1.2, color="black")
    top = float(np.max(t))
    ax.set_ylim(0.0, top * 1.18 if top > 0 else 1.0)
    ax.set_xlim(float(v.min()), float(v.max()))
    ax.set_xlabel("Voltage [V]")
    ax.set_ylabel("Transmittance [a.u.]")
    ax.yaxis.set_major_locator(ticker.MaxNLocator(nbins=11))
    ax.yaxis.set_major_formatter(ticker.FormatStrFormatter("%.2f"))
    ax.grid(True)
    fig.savefig(out_dir / path, dpi=200)
    plt.close(fig)


def fig_eta_vs_voltage(path, an, sweep_rows, sc, out_dir, max_order=4):
    """各级衍射效率 vs 电压（整器件口径）。"""
    if not sweep_rows:
        return
    _setup_font()
    _techwiz_style()
    v = np.array([r["voltage_V"] for r in sweep_rows])
    fig, ax = plt.subplots(figsize=(9.0, 5.6), constrained_layout=True)
    ms = [m for m in range(-max_order, max_order + 1)
          if f"eta_pol_{m:+d}" in sweep_rows[0]]
    cmap = plt.get_cmap("viridis")
    for k, m in enumerate(ms):
        e = np.array([r[f"eta_pol_{m:+d}"] for r in sweep_rows]) * sc
        ax.plot(v, e, "-", lw=1.3, color=cmap(k / max(len(ms) - 1, 1)),
                label=f"m = {m:+d}")
    ax.set_xlim(float(v.min()), float(v.max()))
    ax.set_ylim(bottom=0)
    ax.set_xlabel("Voltage [V]")
    ax.set_ylabel("Diffraction efficiency")
    ax.grid(True)
    ax.legend(loc="upper left", bbox_to_anchor=(1.005, 1.0), title="order")
    fig.savefig(out_dir / path, dpi=200)
    plt.close(fig)


# ============================================================ 远场衍射光斑
def _smooth_noise(rng, shape, sigma_px):
    """单位方差的平滑噪声（FFT 高斯滤波）——给光斑加颗粒/散斑，别太数学。"""
    n = rng.standard_normal(shape)
    ny, nx = shape
    fy = np.fft.fftfreq(ny)[:, None]
    fx = np.fft.fftfreq(nx)[None, :]
    g = np.exp(-2.0 * np.pi ** 2 * sigma_px ** 2 * (fx ** 2 + fy ** 2))
    out = np.real(np.fft.ifft2(np.fft.fft2(n) * g))
    s = float(out.std())
    return out / s if s > 0 else out


def spot_intensity(rows, xr, yr, nx=2400, ny=None, sigma=0.18, halo=0.015,
                   gamma=1.0, noise=0.10, seed=0, jitter=0.03, bloom=0.06):
    """把各级衍射效率铺成"相机拍到"的远场强度图（黑底、热色标、带一点噪点）。

    rows   : eta_table() 的行（theta_out_deg / eta / eta_pol / propagating）
    xr, yr : 视场半宽（度）；ny 省略时按 x/y 角分辨率相同自动定 → 光斑是正圆
    sigma  : 光斑高斯半宽（度），中心亮、边缘暗
    halo   : 光斑外围的弱散射晕（很小）
    gamma  : 显示 gamma，默认 1.0 = 线性强度（不做 log/幂次压缩）
    noise  : 噪点强度（只加在亮斑上一点点颗粒 + 暗场极淡底噪）
    jitter : 各级次亮度的轻微随机起伏
    bloom  : 亮斑过曝扩散（越亮越大，像真实相机）
    返回 (thx, thy, I)，I ∈ [0,1]。
    """
    if ny is None:
        ny = max(64, int(round(nx * yr / xr)))      # 保证 x/y 角分辨率一致 → 圆斑
    rng = np.random.default_rng(int(seed))
    thx = np.linspace(-xr, xr, nx)
    thy = np.linspace(-yr, yr, ny)
    X, Y = np.meshgrid(thx, thy)
    spots = [(float(r["theta_out_deg"]), float(r["eta_pol"]))
             for r in rows if r.get("propagating") and float(r["eta_pol"]) > 0]
    if not spots:
        return thx, thy, np.zeros_like(X)
    amax = max(a for _, a in spots)
    I = np.zeros_like(X)
    for x0, a in spots:
        if jitter:
            a *= max(0.0, 1.0 + jitter * float(rng.standard_normal()))
        d2 = (X - x0) ** 2 + Y ** 2
        I += a * np.exp(-0.5 * d2 / sigma ** 2)          # 中心亮的高斯核
        if halo > 0:
            I += halo * a * (sigma ** 2 / (sigma ** 2 + d2)) ** 1.5
        if bloom > 0:   # 越亮的斑扩散越大（过曝），弱斑不受影响
            rel = min(1.0, a / amax) ** 1.5
            I += bloom * a * rel * np.exp(-0.5 * d2 / (2.4 * sigma) ** 2)
    peak = float(I.max())
    if peak <= 0:
        return thx, thy, I
    I = I / peak                                         # 线性强度（不做 log）
    if gamma != 1.0:
        I = np.power(I, gamma)
    if noise > 0:
        # 只加很轻的颗粒：乘性 ±(0.4×noise)，再垫一点点暗场底噪；不改变光斑轮廓
        I = I * (1.0 + 0.15 * noise * _smooth_noise(rng, I.shape, 1.4))
        floor = np.clip(_smooth_noise(rng, I.shape, 0.7), 0.0, None)
        I = I + 0.06 * noise * floor
    return thx, thy, np.clip(I, 0.0, 1.0)


def spot_fov(rows, margin=1.8, xmin=12.0):
    """镜头视场：按"强度 ≥ 峰值 0.1%"的最外侧级次留足余量（默认拉宽到 1.8 倍）。"""
    prop = [r for r in rows if r.get("propagating")]
    pw = [float(r.get("eta_pol", r.get("eta", 0.0))) for r in prop]
    emax = max(pw, default=0.0)
    strong = [abs(float(r["theta_out_deg"])) for r, a in zip(prop, pw)
              if emax > 0 and a >= 1e-3 * emax]
    xr = max(xmin, margin * (max(strong) if strong else 0.0))
    return xr, max(4.0, 0.36 * xr)


def fig_diffraction_spots(path, an, volt, fov=None, sigma=0.18, px=2400,
                          halo=0.015, gamma=1.0, noise=0.10, theta_in=0.0,
                          max_order=None, seed=0, label=None):
    """远场衍射光斑图：拉宽镜头、拉长画幅、黑底 + 热色标 + 线性光强。"""
    if not HAVE_MPL:
        return None
    rows, _ = an.eta_table(volt, theta_in, max_order=max_order)
    if fov is None:
        xr, yr = spot_fov(rows)
    else:
        xr, yr = float(fov[0]), float(fov[1])
    thx, thy, I = spot_intensity(rows, xr, yr, int(px), None, sigma, halo, gamma,
                                 noise, seed)
    _setup_font()
    # 画幅比例 = 视场比例，像素才是方的，光斑才是圆的
    fig_h = 4.0
    fig_w = max(6.0, fig_h * (xr / yr))
    fig, ax = plt.subplots(figsize=(fig_w, fig_h), constrained_layout=True)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("black")
    ax.imshow(I, extent=[-xr, xr, -yr, yr], origin="lower", cmap="hot",
              vmin=0.0, vmax=1.0, interpolation="bilinear", aspect="auto")
    ax.set_xlim(-xr, xr)
    ax.set_ylim(-yr, yr)
    ax.xaxis.set_major_locator(ticker.MaxNLocator(nbins=9, prune=None))
    ax.yaxis.set_major_locator(ticker.MaxNLocator(nbins=5, prune=None))
    ax.set_xlabel("θx (deg)", fontsize=15, fontweight="bold")
    ax.set_ylabel("θy (deg)", fontsize=15, fontweight="bold")
    ax.tick_params(direction="out", length=3, width=0.8, color="0.4",
                   labelcolor="0.15", labelsize=11)
    for s in ax.spines.values():
        s.set_color("0.45")
        s.set_linewidth(0.8)
    if label:
        ax.text(0.988, 0.05, label, transform=ax.transAxes, ha="right", va="bottom",
                color="0.9", fontsize=10)
    fig.savefig(path, dpi=200, facecolor="white")
    plt.close(fig)
    return {"xr": xr, "yr": yr, "peak": float(I.max())}


def spot_fov_union(an, volt, thetas, max_order=None, margin=1.15, xmax=45.0):
    """斜入射系列统一视场：所有角度里最外侧可见级次 + 余量。"""
    outer = 0.0
    for th in thetas:
        rows, _ = an.eta_table(volt, float(th), max_order=max_order)
        prop = [r for r in rows if r.get("propagating")]
        pw = [float(r.get("eta_pol", 0.0)) for r in prop]
        emax = max(pw, default=0.0)
        if emax <= 0:
            continue
        strong = [abs(float(r["theta_out_deg"])) for r, a in zip(prop, pw)
                  if a >= 1e-3 * emax]
        if strong:
            outer = max(outer, max(strong))
    xr = min(max(12.0, margin * outer), xmax)   # 角度范围太大时收一收，别把光斑压成点
    return xr, max(4.0, 0.36 * xr)


def write_spot_csv(path, an, volt, sc=1.0, theta_in=0.0, max_order=None):
    """各级次的方向与效率（画光斑用的同一份数据）。"""
    rows, _ = an.eta_table(volt, theta_in, max_order=max_order)
    with Path(path).open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["m", "theta_out_deg", "eta_lc", "eta_pol", "eta_dev",
                    "propagating", "voltage_V", "theta_in_deg"])
        for r in rows:
            w.writerow([r["m"], f"{r['theta_out_deg']:.4f}", f"{r['eta']:.6f}",
                        f"{r['eta_pol']:.6f}", f"{r['eta_pol'] * sc:.6f}",
                        int(bool(r["propagating"])), f"{volt:.3f}",
                        f"{theta_in:.3f}"])


# ============================================================ CLI / main
def main(argv=None):
    ap = argparse.ArgumentParser(
        description="TechWiz LCD 3D 指向矢 → 液晶相位分布 → 斜入射琼斯效率")
    ap.add_argument("--root", default=None,
                    help="TechWiz 工程根目录（含 .mesh 与 <Proj>/LC）；"
                         "省略时按脚本所在位置自动探测")
    ap.add_argument("--proj", default=None, help="工程名（默认自动）")
    ap.add_argument("--mesh", default=None, help="指定 .mesh 路径")
    ap.add_argument("--out", default=None,
                    help="输出目录（默认：脚本所在目录下的 analysis/）")
    ap.add_argument("--voltage", default="auto",
                    help="auto | jones | trn | diff | 数值(V)；auto=TechWiz 透过率峰，"
                         "trn=正入射总透过率峰，diff=非零级衍射效率总和最大")
    ap.add_argument("--voltage-side", default="auto", choices=["auto", "neg", "pos", "all"],
                    help="取哪一侧的电压帧：auto=按 T(V) 曲线所在半轴定（负电压工程"
                         "自动只取 0 与负电压帧），neg/pos=强制负/正，all=两面都要")
    ap.add_argument("--wl", type=float, default=None, help="波长 nm（默认取 trn.in）")
    ap.add_argument("--ne", type=float, default=None, help="液晶 n_e（默认取 trn.in）")
    ap.add_argument("--no", type=float, default=None, help="液晶 n_o（默认取 trn.in）")
    ap.add_argument("--period", type=float, nargs=2, default=None, help="横向周期 Lx Ly (µm)")
    ap.add_argument("--mode", default="1d", choices=["auto", "1d", "2d"],
                    help="衍射模型维度（auto：y 向变化小则用 1d）")
    ap.add_argument("--band", type=float, nargs=2, default=(0.15, 0.85),
                    help="1d 模式下 y 向平均区间（0–1）")
    ap.add_argument("--nx", type=int, default=121, help="x 网格数")
    ap.add_argument("--ny", type=int, default=81, help="y 网格数")
    ap.add_argument("--k-nn", type=int, default=8, help="IDW 近邻数")
    ap.add_argument("--power", type=float, default=2.0, help="IDW 幂指数")
    ap.add_argument("--subdiv", type=int, default=3, help="z 向每层细分数")
    ap.add_argument("--max-order", type=int, default=8, help="计入的衍射级次上限")
    ap.add_argument("--polarization", default="lcp", choices=list(INCIDENT),
                    help="无偏振片时的入射偏振态")
    ap.add_argument("--polarizer", default="auto",
                    help="外部起偏/检偏器：auto | none | 起偏:检偏（角度，如 90:0）")
    ap.add_argument("--angles", type=float, nargs=3, default=(-50.0, 50.0, 1.0),
                    metavar=("START", "STOP", "STEP"),
                    help="衍射效率表的角度范围（默认 ±50°，步长 1°）")
    ap.add_argument("--trn-step", type=float, default=0.25,
                    help="总透过率曲线 T(θ) 的角度步长（默认 0.25°，保证曲线连续）")
    ap.add_argument("--per-voltage-step", type=float, default=0.5,
                    help="逐电压 T(θ) 的角度步长（默认 0.5°）")
    ap.add_argument("--spots", dest="spots", action="store_true", default=True,
                    help="输出远场衍射光斑图（默认开）")
    ap.add_argument("--no-spots", dest="spots", action="store_false",
                    help="不输出远场衍射光斑")
    ap.add_argument("--spots-voltage", default="auto",
                    help="光斑图用哪个电压：auto=最优电压 | 数值(V)")
    ap.add_argument("--spots-fov", type=float, nargs=2, default=None,
                    metavar=("XR", "YR"),
                    help="光斑图视场半宽（度）；默认按最外侧可见级次自动拉宽")
    ap.add_argument("--spots-sigma", type=float, default=0.18,
                    help="单个光斑的高斯半宽（度，默认 0.18°）")
    ap.add_argument("--spots-px", type=int, default=2400,
                    help="光斑图宽度像素（高度按视场比例自动，默认 2400）")
    ap.add_argument("--spots-gamma", type=float, default=1.0,
                    help="显示 gamma，默认 1.0 = 线性光强（不想要 log 就别动）")
    ap.add_argument("--spots-noise", type=float, default=0.10,
                    help="光斑图噪点强度（0 = 无噪点，默认 0.10）")
    ap.add_argument("--spots-seed", type=int, default=0, help="噪点/抖动随机种子")
    ap.add_argument("--spots-max-order", type=int, default=12,
                    help="光斑图计入的最高级次（默认 12，比扫描用的 max-order 宽）")
    ap.add_argument("--spots-per-voltage", dest="spots_per_voltage",
                    action="store_true", default=True,
                    help="每个电压出一张光斑图 → spots_voltage/（默认开）")
    ap.add_argument("--no-spots-per-voltage", dest="spots_per_voltage",
                    action="store_false", help="不输出逐电压光斑")
    ap.add_argument("--spots-oblique", dest="spots_oblique",
                    action="store_true", default=True,
                    help="斜入射系列光斑 → spots_oblique/（默认开）")
    ap.add_argument("--no-spots-oblique", dest="spots_oblique",
                    action="store_false", help="不输出斜入射光斑")
    ap.add_argument("--spots-oblique-angles", type=float, nargs=3,
                    default=(-20.0, 20.0, 5.0), metavar=("START", "STOP", "STEP"),
                    help="斜入射光斑的入射角范围（默认 -20…20°，步长 5°）")
    ap.add_argument("--psi", type=float, default=0.0, help="入射面方位角（0 = x–z 面）")
    ap.add_argument("--n-in", type=float, default=1.0)
    ap.add_argument("--n-out", type=float, default=1.0)
    ap.add_argument("--no-sweep", dest="sweep", action="store_false", default=True)
    ap.add_argument("--selftest", action="store_true", help="只跑模型自检")
    args = ap.parse_args(argv)

    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

    if args.selftest:
        selftest()
        return

    script_dir = Path(__file__).resolve().parent
    proj = locate(None if args.root is None else Path(args.root), args.proj, args.mesh)
    trn = parse_trans_volt_grp(proj.trans_grp) if proj.trans_grp else None

    # 帧表：磁盘实有 + 容器标签（负电压帧只存在于磁盘上，必须补进来）
    n_container, n_disk = len(proj.container_frames), len(proj.disk_frames)
    n_disk_raw = n_disk + sum(proj.frame_groups.get("dropped", {}).values())
    n_disk_only = sum(1 for f in proj.frames if f.get("source") == "disk")
    n_missing = sum(1 for f in proj.container_frames
                    if not (proj.frame_dir / f["name"]).is_file())
    side = args.voltage_side
    if side == "auto" and args.voltage.lower() not in ("auto", "trn", "jones"):
        # 手动指定电压：这一侧若压根没有该电压的帧，才放开成两面都取
        try:
            want = float(args.voltage)
        except ValueError:
            want = None
        if want is not None:
            near = _nearest_frame(proj.frames, want)
            if near is None or abs(near["volt"] - want) > 1.5 * (proj.frame_step or 0.1):
                side = "all"
    proj.frames = pick_side(proj.frames, side,
                            trn["voltage"] if trn is not None else None)
    proj.frame_step = frame_step(proj.frames)
    if not proj.frames:
        raise SystemExit(f"{proj.frame_dir}: 没有可用电压帧")

    wl_nm = args.wl or proj.lc_params["wavelength_nm"]
    ne = args.ne or proj.lc_params["ne"]
    no = args.no or proj.lc_params["no"]
    f0 = parse_dat_frame(probe_frame(proj))
    nodes_probe = parse_mesh_nodes(proj.mesh, expect_n=f0["n_node"])
    if args.period:
        period = tuple(args.period)
    else:   # 周期取液晶区在 x/y 上的跨度（网格带光晕时 max 并不等于周期）
        _xl = nodes_probe["x_um"][f0["lc_mask"]]
        _yl = nodes_probe["y_um"][f0["lc_mask"]]
        period = (float(_xl.max() - _xl.min()), float(_yl.max() - _yl.min()))
    out_dir = Path(args.out) if args.out else (
        script_dir if script_dir.name.lower() == "analysis" else script_dir / "analysis")
    out_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 80)
    print(f"工程      : {proj.name}")
    print(f"根目录    : {proj.root}")
    print(f"工程目录  : {proj.frame_dir.parents[1]}（与 OPTICS 同级）")
    print(f"网格文件  : {proj.mesh}")
    print(f"输出目录  : {out_dir}")
    print(f"网格      : {nodes_probe['n_node']} 节点（节点表偏移 {nodes_probe['offset']}）")
    v_lo, v_hi = float(proj.frames[0]["volt"]), float(proj.frames[-1]["volt"])
    print(f"电压帧    : {len(proj.frames)} 帧，{v_lo:.3f} – {v_hi:.3f} V"
          f"（步长 ≈{proj.frame_step:.3f} V）")
    if proj.frame_groups:
        drop = "、".join(f"{n} 节点 × {c} 帧"
                        for n, c in sorted(proj.frame_groups["dropped"].items()))
        print(f"网格一致帧: 只用 {proj.frame_groups['kept']} 节点那一套（{n_disk} 帧）；"
              f"已忽略 {drop}（另一套网格的旧输出，混用会算错）")
    if n_disk_only or n_missing or n_disk_raw != n_disk:
        print(f"帧来源    : 磁盘实有 {n_disk_raw} 帧 → 采用 {n_disk} 帧 / "
              f"容器登记 {n_container} 帧"
              f"（容器缺文件 {n_missing} 个，按文件名补入 {n_disk_only} 帧）")
        neg = [f for f in proj.frames if float(f["volt"]) < -1e-9]
        if neg:
            print(f"负电压帧  : {len(neg)} 个，"
                  f"{min(float(f['volt']) for f in neg):.3f} – "
                  f"{max(float(f['volt']) for f in neg):.3f} V（已识别）")
    print(f"波长/折射率: {wl_nm:.1f} nm   ne={ne:.4f}  no={no:.4f}  Δn={ne - no:.4f}")
    print(f"周期      : Lx={period[0]:.3f} µm  Ly={period[1]:.3f} µm")
    if proj.str_file:
        st = parse_str(proj.str_file)
        print("层结构    : " + " | ".join(
            f"{z.get('MATERIAL', '?')} {1e9 * (z.get('THICKNESS') or 0):.0f}nm" for z in st)
              + f"   总厚 {1e9 * sum((z.get('THICKNESS') or 0) for z in st):.0f} nm")

    an = Analyzer(proj, args, wl_nm, ne, no, period)
    print(f"LC 层     : {an.grid.thickness:.3f} µm，{len(an.grid.levels)} 个剖分面 "
          f"({', '.join(f'{z:.2f}' for z in an.grid.levels)} µm)")

    # ---------- 起偏/检偏器
    pol_fit = None
    if args.polarizer.lower() == "none":
        an.pol = None
        print("偏振片    : 未配置（输出的是液晶层出口的功率分数，0 V 时为 1）")
    elif args.polarizer.lower() == "auto":
        if trn is not None and trn["voltage"].size:
            pol_fit = detect_polarizer(an, trn)
        if pol_fit is not None:
            an.pol = pol_fit["polarizer"]
            print(f"偏振片    : 自动识别 {an.pol.label}"
                  f"（与 TechWiz T(V) 相关系数 {pol_fit['corr']:+.3f}，"
                  f"透过率标定 ×{an.pol.scale:.3f}）")
        else:
            an.pol = Polarizer(90.0, 0.0)
            print(f"偏振片    : 无透过率曲线可比对，按液晶初始取向取 {an.pol.label}")
    else:
        a, b = [float(v) for v in args.polarizer.replace("/", ":").split(":")]
        an.pol = Polarizer(a, b)
        print(f"偏振片    : 手动指定 {an.pol.label}")

    # ---------- 自动判断 1d / 2d
    if args.mode == "auto":
        d2 = an.dirs_field(proj.frames[len(proj.frames) // 2]["volt"])["d2"]
        ny = d2.shape[1]
        j0, j1 = int(args.band[0] * ny), max(int(args.band[1] * ny), int(args.band[0] * ny) + 1)
        ang = np.degrees(np.arccos(np.clip(d2[:, j0:j1, :, 2], -1, 1)))
        spread = float(np.nanmax(np.std(ang, axis=1)))      # 各层在带内的 y 向标准差
        args.mode = "2d" if spread > 25.0 else "1d"
        print(f"模型维度  : 自动判定 {args.mode}"
              f"（y∈[{args.band[0]:.2f},{args.band[1]:.2f}] 内倾角标准差最大 {spread:.1f}°）")

    # ---------- 扫电压
    sweep_rows = []
    if args.sweep:
        print("\n[1/4] 电压扫描 → 正入射衍射效率 ...")
        rows, res = None, None
        for fr in proj.frames:
            r, res = an.eta_table(fr["volt"], 0.0)
            d = {f"eta_{x['m']:+d}": x["eta"] for x in r}
            dp = {f"eta_pol_{x['m']:+d}": x["eta_pol"] for x in r}
            t_pol = float(sum(x["eta_pol"] for x in r))
            sweep_rows.append({"voltage_V": fr["volt"],
                               "retardance_mean_rad": float(np.mean(res["retardance"])),
                               "retardance_over_pi": float(np.mean(res["retardance"]) / np.pi),
                               "T_pol": t_pol, **dp, **d})
            print(f"   {fr['volt']:5.2f} V  Γ̄={np.mean(res['retardance']) / np.pi:4.2f}π"
                  f"  T_pol={t_pol:.4f}"
                  f"  η_pol(−2)={dp.get('eta_pol_-2', 0):.4f}"
                  f" η_pol(−1)={dp.get('eta_pol_-1', 0):.4f}"
                  f" η_pol(0)={dp.get('eta_pol_+0', 0):.4f}"
                  f" η_pol(+1)={dp.get('eta_pol_+1', 0):.4f}")

    # ---------- 正入射总透过率峰电压（用于 T(θ) 曲线；也可作 V_opt）
    v_tmax, t_tmax = None, -1.0
    for fr in proj.frames:
        tt = an.transmitted(float(fr["volt"]))
        if tt > t_tmax:
            v_tmax, t_tmax = float(fr["volt"]), float(tt)
    print(f"\n正入射总透过率峰：{t_tmax:.4f} @ {v_tmax:.2f} V"
          f"（总透过率 = 逐点透过率面积平均 = 全级次之和）")

    # ---------- 最优电压
    if args.voltage.lower() == "trn":
        v_opt = v_tmax
        print(f"\n最优电压  : {v_opt:.2f} V（正入射总透过率峰）")
    elif args.voltage.lower() == "jones":
        if not sweep_rows:
            raise SystemExit("--voltage jones 需要电压扫描，请勿加 --no-sweep")
        k = max(range(len(sweep_rows)),
                key=lambda i: max(sweep_rows[i].get("eta_-1", 0), sweep_rows[i].get("eta_+1", 0)))
        v_opt = sweep_rows[k]["voltage_V"]
        print(f"\n最优电压  : {v_opt:.2f} V（琼斯一级效率峰）")
    elif args.voltage.lower() in ("diff", "eta"):
        if not sweep_rows:
            raise SystemExit("--voltage diff 需要电压扫描，请勿加 --no-sweep")
        def _non0(row):                     # 非零级衍射效率之和（光栅口径）
            return sum(v for k, v in row.items()
                       if k.startswith("eta_pol_") and k != "eta_pol_+0")
        k = max(range(len(sweep_rows)), key=lambda i: _non0(sweep_rows[i]))
        v_opt = sweep_rows[k]["voltage_V"]
        print(f"\n最优电压  : {v_opt:.2f} V（非零级衍射效率总和最大，"
              f"Ση(m≠0)={_non0(sweep_rows[k]):.4f}）")
    elif args.voltage.lower() == "auto":
        if trn is not None and trn["voltage"].size:
            v_opt = float(trn["voltage"][int(np.argmax(trn["transmittance"]))])
            print(f"\n最优电压  : {v_opt:.2f} V（TechWiz 透过率峰 "
                  f"{trn['transmittance'].max():.4f} a.u.）")
        elif sweep_rows:
            k = max(range(len(sweep_rows)),
                    key=lambda i: max(sweep_rows[i].get("eta_-1", 0),
                                      sweep_rows[i].get("eta_+1", 0)))
            v_opt = sweep_rows[k]["voltage_V"]
            print(f"\n最优电压  : {v_opt:.2f} V（琼斯一级效率峰，无透过率曲线）")
        else:
            v_opt = float(proj.frames[len(proj.frames) // 2]["volt"])
            print(f"\n最优电压  : {v_opt:.2f} V（中位电压）")
    else:
        v_opt = float(args.voltage)
        print(f"\n最优电压  : {v_opt:.2f} V（手动指定）")

    # 曲线给的峰电压不一定有帧（例如强制 --voltage-side pos 而 T(V) 是负电压曲线）
    near = _nearest_frame(proj.frames, v_opt)
    if near is not None and abs(float(near["volt"]) - v_opt) > 1.5 * proj.frame_step:
        print(f"   注：{v_opt:+.2f} V 没有对应的帧，改用最近的 "
              f"{float(near['volt']):+.2f} V 帧")
        v_opt = float(near["volt"])

    # ---------- 相位诊断（只在终端打印，不写文件）
    print(f"[2/4] {v_opt:.2f} V 下的液晶相位 ...")
    fld = an.dirs_field(v_opt)
    khat0 = wavevector(0.0, args.psi, args.n_in, an.n_lc)
    gam1d = retardance(fld["sl1"], fld["dzs1"], khat0, an.ne, an.no, an.wl_um)
    d_eff = float(np.sum(fld["dzs1"]))
    gam_mean = float(gam1d.mean())
    dnavg = gam_mean * an.wl_um / (2 * np.pi * d_eff)
    print(f"   LC 厚度 d = {d_eff:.3f} µm，琼斯薄片 {fld['sl1'].shape[0]} 片")
    print(f"   Γ 范围 = [{gam1d.min():.3f}, {gam1d.max():.3f}] rad "
          f"= [{gam1d.min() / np.pi:.2f}, {gam1d.max() / np.pi:.2f}]π，"
          f"均值 {gam_mean / np.pi:.2f}π")
    print(f"   有效双折射 <Δn_eff> = {dnavg:.4f}（体材料 Δn = {an.ne - an.no:.4f}）")

    # ---------- 整器件总透过率 vs 入射角（单一电压，连续曲线）
    # 标定系数：让模型的峰值与 TechWiz T.grp 的峰值一致（外部偏振片自身透过率）
    sc_dev = an.pol.scale if an.pol is not None else 1.0
    if trn is not None and trn["voltage"].size and t_tmax > 0:
        sc_dev = float(trn["transmittance"].max() / t_tmax)
    print(f"[3/4] 整器件总透过率 T(θ)，θ ∈ [{args.angles[0]:+.0f}°, "
          f"{args.angles[1]:+.0f}°]，@ {v_tmax:.2f} V")
    print(f"   器件透过率 = 液晶层+检偏器 × {sc_dev:.4f}（TechWiz T.grp 峰值标定）")
    th_trn = np.arange(args.angles[0], args.angles[1] + 1e-9, args.trn_step)
    t_trn = np.array([an.transmitted(v_tmax, float(x)) for x in th_trn])
    t_dev = t_trn * sc_dev
    t_top = float(t_dev.max())
    dmax = float(np.max(np.abs(np.diff(t_dev)))) if th_trn.size > 1 else 0.0
    print(f"   {th_trn.size} 个角点（步长 {args.trn_step}°），相邻点最大跳变 {dmax:.5f}")
    for xe in (th_trn[0], 0.0, th_trn[-1]):
        ie = int(np.argmin(np.abs(th_trn - xe)))
        print(f"   θ = {th_trn[ie]:+6.1f}°   器件 T = {t_dev[ie]:.5f}")
    with (out_dir / "T_angle.csv").open(
            "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["theta_in_deg", "T_device", "T_lc_layer",
                    "voltage_V", "wavelength_nm"])
        for x, td, tl in zip(th_trn, t_dev, t_trn):
            w.writerow([f"{x:.3f}", f"{td:.6f}", f"{tl:.6f}",
                        f"{v_tmax:.3f}", f"{wl_nm:.1f}"])

    # ---------- 各级衍射效率 vs 电压（整器件口径）
    if sweep_rows:
        for row in sweep_rows:
            for m in range(-args.max_order, args.max_order + 1):
                key = f"eta_pol_{m:+d}"
                if key in row:
                    row[f"eta_dev_{m:+d}"] = row[key] * sc_dev
        _write_csv(out_dir / "eta_volt.csv", sweep_rows)

    # ---------- 每个电压一张 T(θ)（按仿真电压步长）
    per_dir = out_dir / "angles"
    per_dir.mkdir(parents=True, exist_ok=True)
    th_pv = np.arange(args.angles[0], args.angles[1] + 1e-9, args.per_voltage_step)
    n_v = len(proj.frames)
    print(f"[3b/4] 每个电压的斜入射透射率：{n_v} 帧 × {th_pv.size} 角点"
          f"（步长 {args.per_voltage_step}°）→ {per_dir.name}/")
    for k, fr in enumerate(proj.frames):
        vv = float(fr["volt"])
        tl = np.array([an.transmitted(vv, float(x)) for x in th_pv])
        td = tl * sc_dev
        stem = f"{vv:.1f}V"
        with (per_dir / f"{stem}.csv").open("w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["theta_in_deg", "T_device", "T_lc_layer",
                        "voltage_V", "wavelength_nm"])
            for x, a, b in zip(th_pv, td, tl):
                w.writerow([f"{x:.3f}", f"{a:.6f}", f"{b:.6f}",
                            f"{vv:.3f}", f"{wl_nm:.1f}"])
        if HAVE_MPL:
            fig_angle_curve(f"{stem}.png", th_pv, td, vv, per_dir, ymax=t_top,
                            figsize=(7.0, 4.4))
        if (k + 1) % 10 == 0 or k + 1 == n_v:
            print(f"   {k + 1}/{n_v}")

    # ---------- 远场衍射光斑（黑底 + 热色标 + 噪点）
    v_spot = None
    spot_xy = None
    if args.spots:
        v_spot = v_opt
        if args.spots_voltage.lower() != "auto":
            v_spot = float(args.spots_voltage)
        near = _nearest_frame(proj.frames, v_spot)
        if near is not None:
            v_spot = float(near["volt"])
        n_ord = max(int(args.max_order), int(args.spots_max_order))
        print(f"\n[4/4] 远场衍射光斑 @ {v_spot:+.2f} V（级次 ±{n_ord}）...")
        _rows_spot, _ = an.eta_table(v_spot, max_order=n_ord)
        _nz = sum(float(r["eta_pol"]) for r in _rows_spot if r["m"] != 0)
        _all = sum(float(r["eta_pol"]) for r in _rows_spot)
        info = fig_diffraction_spots(out_dir / "diffraction_spots.png", an, v_spot,
                                     fov=args.spots_fov, sigma=args.spots_sigma,
                                     px=args.spots_px, gamma=args.spots_gamma,
                                     noise=args.spots_noise, seed=args.spots_seed,
                                     max_order=n_ord)
        write_spot_csv(out_dir / "diffraction_orders.csv", an, v_spot, sc_dev,
                       max_order=n_ord)
        if info:
            spot_xy = (info["xr"], info["yr"])
            print(f"   视场 θx ±{info['xr']:.1f}°、θy ±{info['yr']:.1f}°，"
                  f"光斑 σ = {args.spots_sigma:.2f}°、噪点 {args.spots_noise:.2f}")
        if _all > 0 and _nz < 0.01 * _all:
            print(f"   提示：{v_spot:+.2f} V 时能量几乎全在零级"
                  f"（m≠0 仅占 {100 * _nz / _all:.2f}%），图上只会看到一个光斑；"
                  f"要看衍射图样用 --voltage diff 或 --spots-voltage <V>")
        fov0 = args.spots_fov or spot_xy

        # ① 不同电压 → spots_voltage/
        if args.spots_per_voltage and HAVE_MPL:
            sdir = out_dir / "spots_voltage"
            sdir.mkdir(parents=True, exist_ok=True)
            for k, fr in enumerate(proj.frames):
                fig_diffraction_spots(sdir / f"{float(fr['volt']):+.1f}V.png", an,
                                      float(fr["volt"]), fov=fov0,
                                      sigma=args.spots_sigma, px=args.spots_px,
                                      gamma=args.spots_gamma, noise=args.spots_noise,
                                      seed=args.spots_seed + k, max_order=n_ord)
            print(f"   逐电压光斑 → {sdir.name}/（{len(proj.frames)} 张）")

        # ② 不同入射角 → spots_oblique/
        if args.spots_oblique and HAVE_MPL:
            odir = out_dir / "spots_oblique"
            odir.mkdir(parents=True, exist_ok=True)
            a0, a1, da = args.spots_oblique_angles
            thetas = np.arange(a0, a1 + 1e-9, da)
            ofov = (args.spots_fov if args.spots_fov else
                    spot_fov_union(an, v_spot, thetas, max_order=n_ord))
            for k, th in enumerate(thetas):
                fig_diffraction_spots(odir / f"{float(th):+.0f}deg.png", an, v_spot,
                                      fov=ofov, sigma=args.spots_sigma,
                                      px=args.spots_px, gamma=args.spots_gamma,
                                      noise=args.spots_noise, theta_in=float(th),
                                      seed=args.spots_seed + 100 + k, max_order=n_ord)
            print(f"   斜入射光斑 → {odir.name}/（{len(thetas)} 张，"
                  f"{a0:+.0f}…{a1:+.0f}° 步长 {da:g}°，视场 ±{ofov[0]:.1f}°）")

    # ---------- 出图：T_angle / T_volt / eta_volt
    if HAVE_MPL:
        fig_angle_curve("T_angle.png", th_trn, t_dev,
                        v_tmax, out_dir, ymax=t_top, figsize=(9.0, 5.6))
        fig_total_transmittance_voltage("T_volt.png", an,
                                        sweep_rows, sc_dev, out_dir)
        fig_eta_vs_voltage("eta_volt.png", an, sweep_rows, sc_dev, out_dir,
                           max_order=min(args.max_order, 4))

    summary = {"project": proj.name, "root": str(proj.root),
               "wavelength_nm": wl_nm, "ne": ne, "no": no,
               "optimal_voltage_V": float(v_opt), "tmax_voltage_V": float(v_tmax),
               "device_transmittance_scale": float(sc_dev),
               "spots_voltage_V": (None if v_spot is None else float(v_spot)),
               "T_device_0deg": float(t_dev[int(np.argmin(np.abs(th_trn)))]),
               "T_device_at_minus50": float(t_dev[0]),
               "T_device_at_plus50": float(t_dev[-1])}

    print(f"\n完成 → {out_dir}")
    for f in sorted(out_dir.iterdir()):
        if f.is_file() and f.suffix in (".png", ".csv"):
            print(f"   {f.name:38s} {f.stat().st_size / 1024:8.1f} kB")
    if per_dir.is_dir():
        print(f"   {per_dir.name + '/':38s} {len(list(per_dir.glob('*')))} 个文件")
    for sub in ("spots_voltage", "spots_oblique"):
        d = out_dir / sub
        if d.is_dir():
            print(f"   {sub + '/':38s} {len(list(d.glob('*')))} 个文件")
    return summary


def _write_csv(path: Path, rows):
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def selftest():
    """模型自检：负电压帧名解析；半波片 + 线性方位角 → 一级效率≈1；能量守恒；斜入射连续极限。"""
    cases = {"00.000[V]_300.000[ms].dat": 0.0,
             "00.100[V]_300.000[ms].dat": 0.100,
             "00.-099[V]_300.000[ms].dat": -0.099,
             "-01.-099[V]_300.000[ms].dat": -1.099,
             "-04.-999[V]_300.000[ms].dat": -4.999,
             "05.000[V]_300.000[ms].dat": 5.000}
    for nm, want in cases.items():
        got = voltage_from_name(nm)
        assert got is not None and abs(got - want) < 1e-9, (nm, got, want)
    print(f"[selftest] 电压帧名解析：{len(cases)} 个（含负电压）全部正确")

    ne, no, wl = 1.7, 1.5, 0.55
    dn = ne - no
    d = wl / (2 * dn)                                  # 半波厚度
    nx, period = 512, 20.0
    x = (np.arange(nx) + 0.5) * period / nx
    phi = np.pi * x / period                           # 方位角旋 180°
    dirs = np.stack([np.stack([np.cos(phi), np.sin(phi), np.zeros_like(phi)], axis=-1)])
    dz = np.array([d])
    khat = np.array([0.0, 0.0, 1.0])
    J = jones_cascade(dirs, dz, khat, ne, no, wl)
    e_in = INCIDENT["lcp"]
    amp = order_amplitudes(J, e_in, 2, two_d=False)
    eta = {m: abs(amp[m][0]) ** 2 + abs(amp[m][1]) ** 2 for m in amp}
    tot = sum(eta.values())
    mb = -1 if eta[-1] > eta[1] else 1
    print("[selftest] 半波片 + φ=+πx/Λ 方位角光栅："
          f"η(-1)={eta[-1]:.6f} η(0)={eta[0]:.2e} η(+1)={eta[1]:.6f} Σ={tot:.6f}"
          f"  → 主导级次 m={mb:+d}（符号由 φ 的旋转方向决定）")
    assert eta[mb] > 0.999 and abs(tot - 1) < 1e-6, eta

    # 平滑任意指向矢场（限带，保证功率都在 ±8 级内）：能量守恒
    u = (np.arange(nx) + 0.5) / nx
    th = 0.35 * np.pi + 0.45 * np.sin(2 * np.pi * u + 0.7)
    ph = np.pi * u + 0.6 * np.sin(4 * np.pi * u)
    v = np.stack([np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), np.cos(th)], axis=-1)
    v = np.stack([np.roll(v, 3 * i, axis=0) for i in range(6)])   # 6 片，逐片漂移
    dz2 = np.full(6, 0.3)
    J2 = jones_cascade(v, dz2, khat, ne, no, wl)
    a2 = order_amplitudes(J2, e_in, 8, two_d=False)
    tot2 = sum(abs(a2[m][0]) ** 2 + abs(a2[m][1]) ** 2 for m in a2)
    print(f"[selftest] 任意指向矢场能量守恒：Ση(全部级次)={tot2:.8f}")
    assert abs(tot2 - 1) < 1e-4, tot2   # 残差是 |m|>8 的限带外功率

    # 斜入射连续极限
    k_small = wavevector(1e-6, 0.0, 1.0, 0.5 * (ne + no))
    J3 = jones_cascade(v, dz2, k_small, ne, no, wl)
    print(f"[selftest] 斜入射→正入射连续极限：max|ΔJ|={np.abs(J3 - J2).max():.2e}")
    assert np.abs(J3 - J2).max() < 1e-5
    print("[selftest] 全部通过")


if __name__ == "__main__":
    main()









