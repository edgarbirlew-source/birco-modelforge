"""Rework Batch 01 manufactured GLB finishes without changing verified geometry."""
import argparse
from collections import Counter
from copy import deepcopy
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import json
import math
import struct

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter


CAN = "food-beverage-can-355ml-standard"
SHELF = "furniture-shelf-boltless-five-tier-36x18x72"
KEY = "tool-hex-l-key-6mm-long"
DTYPES = {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
WIDTHS = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
REFERENCES = {
    CAN: [
        {"label": "Ball beverage can manufacturing", "url": "https://www.ball.com/getmedia/4db64513-133d-4fa8-9de0-89fd7c2724f9/How_a_Ball_Metal_Beverage_Can_Is_Made.pdf"},
        {"label": "Cascadia 355 mL can specification", "url": "https://www.cascadiacan.com/wp-content/uploads/2021/01/12oz-Can-Spec-Sheet.pdf"},
    ],
    SHELF: [
        {"label": "Edsal construction and finish references", "url": "https://edsal.com/products/musclerack%E2%84%A2-heavy-duty-z-beam%E2%84%A2-steel-boltless-shelving-with-particleboard-decking"},
        {"label": "Edsal board and frame close-up", "url": "https://static.globalindustrial.com/products/pdf/4607/EDA_UR364P-BLK-1-SPEC.pdf"},
    ],
    KEY: [
        {"label": "STAHLWILLE nickel-plated chrome alloy steel, product 43213006", "url": "https://stahlwille.com/en_gb/products/detail/12768165797"},
    ],
}
NOTES = {
    CAN: "Smooth lacquered color over the cylindrical wall and lower shoulder. The exposed rolled rim, end, tab, rivet, and formed base retain reflective aluminum with subdued forming marks.",
    SHELF: "Pressed wood faces use fine flakes under matte sealer. Cut edges expose coarser compressed chips in oriented layers. Steel uprights and rails have a subdued powder coat, while zinc-colored coupling tabs respond as metal.",
    KEY: "Nickel-plated tool steel uses lengthwise finishing marks and finer end-grind marks on the original 0.7 mm tip transitions. Both working ends retain their verified fit.",
}


class Glb:
    def __init__(self, path):
        self.source = path.read_bytes()
        signature, version, total = struct.unpack_from("<4sII", self.source)
        json_length, json_type = struct.unpack_from("<I4s", self.source, 12)
        binary_length, binary_type = struct.unpack_from("<I4s", self.source, 20 + json_length)
        assert (signature, version, total, json_type, binary_type) == (b"glTF", 2, len(self.source), b"JSON", b"BIN\x00")
        assert binary_length == total - 28 - json_length
        self.doc = json.loads(self.source[20:20 + json_length])
        self.binary = bytearray(self.source[28 + json_length:])
        self.primitives = deepcopy([mesh["primitives"] for mesh in self.doc["meshes"]])
        self.original_nodes = deepcopy(self.doc["nodes"])
        self.doc["images"] = []
        self.doc["textures"] = []
        self.doc["samplers"] = [{"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 10497}]

    def accessor(self, index):
        accessor = self.doc["accessors"][index]
        view = self.doc["bufferViews"][accessor["bufferView"]]
        dtype = np.dtype(DTYPES[accessor["componentType"]])
        width = WIDTHS[accessor["type"]]
        return np.ndarray(
            (accessor["count"], width), dtype=dtype, buffer=self.binary,
            offset=view.get("byteOffset", 0) + accessor.get("byteOffset", 0),
            strides=(view.get("byteStride", width * dtype.itemsize), dtype.itemsize),
        ).copy()

    def view(self, content, target=None):
        self.binary.extend(bytes(-len(self.binary) % 4))
        view = {"buffer": 0, "byteOffset": len(self.binary), "byteLength": len(content)}
        if target is not None:
            view["target"] = target
        self.binary.extend(content)
        index = len(self.doc["bufferViews"])
        self.doc["bufferViews"].append(view)
        return index

    def texture(self, name, values, jpeg=False):
        pixels = np.clip(np.rint(values), 0, 255).astype(np.uint8)
        with BytesIO() as buffer:
            image = Image.fromarray(pixels)
            if jpeg:
                image.save(buffer, "JPEG", quality=94, subsampling=0, optimize=True)
            else:
                image.save(buffer, "PNG", optimize=True)
            view = self.view(buffer.getvalue())
        image_id = len(self.doc["images"])
        mime = "image/jpeg" if jpeg else "image/png"
        self.doc["images"].append({"name": name, "bufferView": view, "mimeType": mime})
        texture_id = len(self.doc["textures"])
        self.doc["textures"].append({"source": image_id, "sampler": 0})
        return {"index": texture_id}

    def add_accessor(self, values, component, accessor_type, target):
        view = self.view(np.asarray(values, dtype=DTYPES[component]).tobytes(), target)
        index = len(self.doc["accessors"])
        self.doc["accessors"].append({
            "bufferView": view, "componentType": component,
            "count": len(values), "type": accessor_type,
        })
        return index

    def split(self, mesh, labels):
        primitive, = mesh["primitives"]
        index = primitive["indices"]
        original = self.doc["accessors"][index]
        triangles = self.accessor(index).reshape(-1, 3)
        primitive.pop("material", None)
        mesh["primitives"] = []
        for material in np.unique(labels):
            chosen = triangles[labels == material].reshape(-1)
            replacement = deepcopy(primitive)
            replacement["material"] = int(material)
            replacement["indices"] = self.add_accessor(chosen, original["componentType"], "SCALAR", 34963)
            mesh["primitives"].append(replacement)

    def positions(self, mesh):
        primitive, = mesh["primitives"]
        return self.accessor(primitive["attributes"]["POSITION"])

    def triangles(self, mesh):
        primitive, = mesh["primitives"]
        return self.accessor(primitive["indices"]).reshape(-1, 3)

    def add_tangents(self, mesh):
        primitive, = mesh["primitives"]
        attrs = primitive["attributes"]
        positions = self.accessor(attrs["POSITION"])
        normal = self.accessor(attrs["NORMAL"])
        uv = self.accessor(attrs["TEXCOORD_0"])
        indices = self.triangles(mesh)
        a, b, c = positions[indices].transpose(1, 0, 2)
        ta, tb, tc = uv[indices].transpose(1, 0, 2)
        d1, d2 = b - a, c - a
        u, v = (tb - ta).T
        x, y = (tc - ta).T
        determinant = u * y - v * x
        assert np.all(abs(determinant) > 1e-9)
        along_u = (d1 * y[:, None] - d2 * v[:, None]) / determinant[:, None]
        along_v = (d2 * u[:, None] - d1 * x[:, None]) / determinant[:, None]
        tangent = np.zeros_like(positions)
        bitangent = np.zeros_like(positions)
        for corners in indices.T:
            np.add.at(tangent, corners, along_u)
            np.add.at(bitangent, corners, along_v)
        tangent -= np.sum(tangent * normal, axis=1, keepdims=True) * normal
        length = np.linalg.norm(tangent, axis=1, keepdims=True)
        assert np.all(length > 1e-9)
        tangent /= length
        handedness = np.where(np.sum(np.cross(normal, tangent) * bitangent, axis=1) < 0, -1, 1)
        attrs["TANGENT"] = self.add_accessor(np.column_stack((tangent, handedness)), 5126, "VEC4", 34962)

    def check(self):
        assert self.doc["nodes"] == self.original_nodes
        for mesh, old in zip(self.doc["meshes"], self.primitives, strict=True):
            old_primitive, = old
            old_geometry = {k: v for k, v in old_primitive["attributes"].items() if k in ("POSITION", "NORMAL", "TANGENT")}
            before = self.accessor(old_primitive["indices"]).reshape(-1, 3)
            after = []
            for primitive in mesh["primitives"]:
                assert {k: v for k, v in primitive["attributes"].items() if k in old_geometry} == old_geometry
                after.extend(self.accessor(primitive["indices"]).reshape(-1, 3).tolist())
            assert Counter(map(tuple, before.tolist())) == Counter(map(tuple, after))

    def write(self, path):
        self.check()
        self.binary.extend(bytes(-len(self.binary) % 4))
        self.doc["buffers"][0]["byteLength"] = len(self.binary)
        metadata = json.dumps(self.doc, separators=(",", ":")).encode()
        metadata += b" " * (-len(metadata) % 4)
        header = struct.pack("<4sIII4s", b"glTF", 2, 28 + len(metadata) + len(self.binary), len(metadata), b"JSON")
        output = header + metadata + struct.pack("<I4s", len(self.binary), b"BIN\x00") + self.binary
        try:
            with path.open("xb") as target:
                target.write(output)
        except FileExistsError:
            if path.read_bytes() != output:
                raise


def material(name, color=(1, 1, 1), roughness=1, metal=0, albedo=None, packed=None, normal=None, coat=None, double_sided=False):
    pbr = {"baseColorFactor": [*color, 1], "metallicFactor": metal, "roughnessFactor": roughness}
    representation = {"name": name, "pbrMetallicRoughness": pbr}
    if albedo:
        pbr["baseColorTexture"] = albedo
    if packed:
        pbr["metallicRoughnessTexture"] = packed
    if normal:
        representation["normalTexture"] = normal
    if coat:
        representation["extensions"] = {"KHR_materials_clearcoat": {
            "clearcoatFactor": coat[0], "clearcoatRoughnessFactor": coat[1],
        }}
    if double_sided:
        representation["doubleSided"] = True
    return representation


def packed_roughness(values):
    gray = np.full_like(values, 255)
    return np.stack((gray, 255 * values, gray), axis=-1)


def normal_from_height(heights, sample_mm):
    x = (np.roll(heights, -1, axis=1) - np.roll(heights, 1, axis=1)) / (2 * sample_mm)
    y = (np.roll(heights, -1, axis=0) - np.roll(heights, 1, axis=0)) / (2 * sample_mm)
    vectors = np.stack((-x, y, np.ones_like(x)), axis=-1)
    return 127.5 + 127.5 * vectors / np.linalg.norm(vectors, axis=-1, keepdims=True)


def random_field(rng, size, sigma):
    field = gaussian_filter(rng.normal(size=(size, size)), sigma, mode="wrap")
    return np.clip(field / field.std(), -2.5, 2.5)


def satin_map(seed, size, roughness, strength, across, along):
    rng = np.random.default_rng(seed)
    hairlines = random_field(rng, size, (across, along))
    patches = random_field(rng, size, (14, 18))
    return packed_roughness(roughness + strength * (0.8 * hairlines + 0.2 * patches))


def beverage_can(glb):
    coating = glb.texture("Clear lacquer roughness", satin_map(106, 256, .34, .012, 2, 3))
    drawn = glb.texture("Drawn aluminum roughness", satin_map(111, 256, .30, .038, 1.3, 14))
    formed = glb.texture("Stamped and rolled aluminum roughness", satin_map(62, 256, .24, .032, 1, 17))
    glb.doc["materials"] = [
        material("Blue printing ink under clear lacquer", (.028, .188, .235), packed=coating, coat=(.74, .24)),
        material("Drawn aluminum bearing ring and dome", (.74, .76, .78), metal=1, packed=drawn),
        material("Formed bare aluminum lid and rolled rim", (.81, .83, .85), metal=1, packed=formed),
        material("Stamped bare aluminum pull tab and rivet", (.72, .74, .76), metal=1, packed=formed),
        material("Stamped aluminum score crease", (.62, .64, .66), roughness=.38, metal=1),
    ]
    used = glb.doc.setdefault("extensionsUsed", [])
    if "KHR_materials_clearcoat" not in used:
        used.append("KHR_materials_clearcoat")
    for mesh in glb.doc["meshes"]:
        name = mesh["name"]
        primitive, = mesh["primitives"]
        if name.endswith("can_shell"):
            centroid_height = glb.positions(mesh)[glb.triangles(mesh), 1].mean(axis=1)
            labels = np.select(
                [centroid_height < .0089, centroid_height >= .1178],
                [1, 2], default=0,
            )
            glb.split(mesh, labels)
        else:
            primitive["material"] = 4 if name.endswith("sealed_score") else 3


@lru_cache(maxsize=2)
def board_surface(seed, edge):
    """Paint original compressed wood flakes in a repeatable 150 mm square."""
    size = 512
    rng = np.random.default_rng(seed)
    pitch = 150 / size
    base = (135, 102, 67) if edge else (183, 151, 111)
    chips = Image.new("RGB", (size, size), base)
    relief = Image.new("L", (size, size), 128)
    color_draw, relief_draw = ImageDraw.Draw(chips), ImageDraw.Draw(relief)
    for _ in range(14500 if edge else 20000):
        x, y = rng.uniform(0, size, 2)
        long_mm = min(rng.lognormal(.69 if edge else .29, .62), 8 if edge else 5)
        short_mm = long_mm * rng.uniform(.26, .63)
        angle = rng.normal(0, .38) if edge else rng.uniform(0, math.tau)
        shades = (-32, -18, -5, 10, 22, 35) if edge else (-20, -10, -4, 6, 13, 22)
        tone = shades[int(rng.integers(len(shades)))]
        delta = tuple(np.clip(np.array(base) + tone + rng.uniform(-4, 4, 3), 0, 255).astype(int))
        height = int(128 + tone * (1.4 if edge else 1.0) + 28)
        polygon = []
        for vertex in range(6):
            theta = math.tau * vertex / 6 + rng.uniform(-.25, .25)
            radius = rng.uniform(.35, .62)
            a, b = radius * math.cos(theta) * long_mm / pitch, radius * math.sin(theta) * short_mm / pitch
            polygon.append((x + a * math.cos(angle) - b * math.sin(angle), y + a * math.sin(angle) + b * math.cos(angle)))
        shifts_x = (0, size) if x < 18 else (0, -size) if x > size - 18 else (0,)
        shifts_y = (0, size) if y < 18 else (0, -size) if y > size - 18 else (0,)
        for shift_x in shifts_x:
            for shift_y in shifts_y:
                coordinates = [(xx + shift_x, yy + shift_y) for xx, yy in polygon]
                color_draw.polygon(coordinates, fill=delta)
                relief_draw.polygon(coordinates, fill=height)
    field = random_field(rng, size, 12) + .4 * random_field(rng, size, 1)
    color = np.asarray(chips.filter(ImageFilter.GaussianBlur(.28))) + (2.2 * field)[..., None]
    height = gaussian_filter(np.asarray(relief, dtype=float), .65, mode="wrap")
    height = (height - 128) / 128 * (.19 if edge else .068)
    roughness = (.82 if edge else .68) - height * (.68 if edge else .55) + .012 * field
    return color, normal_from_height(height, pitch), packed_roughness(roughness)


def steel_shelf(glb, with_tangents=False):
    coat_map = glb.texture("Powder-coat roughness", satin_map(135, 256, .52, .038, .42, .48))
    zinc_map = glb.texture("Zinc-colored steel tab roughness", satin_map(31, 128, .41, .047, .75, 4))
    board_materials = []
    for edge in (False, True):
        name = "Exposed particleboard cut edge" if edge else "Matte sealed particleboard face"
        color, normal, packed = board_surface(7738 if edge else 7793, edge)
        albedo = glb.texture(f"{name} albedo", color, jpeg=True)
        normal = glb.texture(f"{name} normal", normal)
        packed = glb.texture(f"{name} roughness", packed)
        board_materials.append(material(name, albedo=albedo, packed=packed, normal=normal, double_sided=True))
    glb.doc["materials"] = [
        material("Charcoal powder-coated steel", (.045, .050, .055), packed=coat_map, double_sided=True),
        board_materials[0],
        material("Zinc-colored steel slot tabs", (.53, .56, .59), metal=1, packed=zinc_map, double_sided=True),
        board_materials[1],
    ]
    for mesh in glb.doc["meshes"]:
        if mesh["name"].startswith("deck_"):
            if with_tangents:
                glb.add_tangents(mesh)
            triangles = glb.positions(mesh)[glb.triangles(mesh)]
            face = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
            labels = np.where(np.argmax(abs(face), axis=1) == 1, 1, 3)
            glb.split(mesh, labels)


def key_uv(positions):
    x, y, z = positions.T
    # Project to the designed swept elbow in glTF coordinates.
    radius = .009
    corner_z = .035 - radius
    angle = np.clip(np.arctan2(z - corner_z, radius - x), 0, np.pi / 2)
    center_x = radius * (1 - np.cos(angle))
    center_z = corner_z + radius * np.sin(angle)
    lateral = -(x - center_x) * np.cos(angle) + (z - center_z) * np.sin(angle)
    circumferential = np.arctan2(y, lateral) / math.tau
    axial = corner_z + radius * angle
    axial = np.where(z < corner_z, z, axial)
    axial = np.where(x > radius, corner_z + radius * math.pi / 2 + x - radius, axial)
    # A periodic strip makes all six tool flats share the same fine longitudinal pattern.
    return np.column_stack((axial / .031, circumferential)).astype("<f4")


def hex_key(glb):
    satin = glb.texture("Lengthwise nickel finishing marks", satin_map(43213006, 256, .33, .046, .72, 18))
    end = glb.texture("Fine end grinding", satin_map(10765, 256, .27, .029, 1.1, 9))
    glb.doc["materials"] = [
        material("Satin nickel on chrome alloy tool steel", (.55, .57, .59), metal=1, packed=satin, double_sided=True),
        material("Ground drive ends on tool steel", (.63, .65, .67), metal=1, packed=end, double_sided=True),
    ]
    for mesh in glb.doc["meshes"]:
        positions = glb.positions(mesh)
        triangles = glb.triangles(mesh)
        vertices = positions[triangles]
        ends = (vertices[:, :, 0].min(axis=1) >= .18229) | (vertices[:, :, 2].max(axis=1) <= .00071)
        # Keep the planar UVs on the ground caps. Across the shaft's UV wrap,
        # move negative angles one period so a face spans the short arc.
        texcoords = key_uv(positions)
        seam = np.ptp(texcoords[triangles, 1], axis=1) > .5
        glb.split(mesh, np.select((ends, seam), (1, 2), default=0))
        for primitive in mesh["primitives"]:
            surface = primitive["material"]
            if surface == 1:
                continue
            region = texcoords.copy()
            if surface == 2:
                region[:, 1] %= 1
            indices = glb.accessor(primitive["indices"]).reshape(-1, 3)
            a, b, c = region[indices].transpose(1, 0, 2)
            u, v = (b - a).T
            x, y = (c - a).T
            assert np.all(abs(u * y - v * x) > 1e-9)
            primitive["attributes"]["TEXCOORD_0"] = glb.add_accessor(region, 5126, "VEC2", 34962)
            primitive["material"] = 0


REWORK = {CAN: beverage_can, SHELF: steel_shelf, KEY: hex_key}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--asset", choices=tuple(REWORK))
    parser.add_argument("--version", type=int, choices=(2, 3), default=2)
    args = parser.parse_args()
    if args.version == 3 and args.asset != SHELF:
        parser.error("Version 3 is the shelf export with explicit board tangents")
    report = {}
    for asset, rework in REWORK.items():
        if args.asset and args.asset != asset:
            continue
        folder = args.output / asset / f"v{args.version}"
        folder.mkdir(parents=True, exist_ok=True)
        versions = {}
        for lod in ("lod0", "lod1"):
            file = args.source / asset / f"{lod}.glb"
            model = Glb(file)
            if asset == SHELF:
                rework(model, with_tangents=args.version == 3)
            else:
                rework(model)
            target = folder / file.name
            model.write(target)
            versions[file.stem] = {
                "baseline_sha256": sha256(model.source).hexdigest(),
                "revision_sha256": sha256(target.read_bytes()).hexdigest(),
                "bytes": target.stat().st_size,
                "scene_nodes_preserved": True,
                "positions_normals_and_oriented_triangles_preserved": True,
            }
        report[asset] = {"version": args.version, "notes": NOTES[asset], "references": REFERENCES[asset], "exports": versions}
    (args.output / "manufactured-report.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
