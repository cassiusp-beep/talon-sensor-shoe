"""Add modifier volumes (with their own print settings) to objects in a Bambu Studio .3mf project.

Why: Bambu Studio's --load-assemble-list rejects modifier parts ("only normal part can have height ranges", 02.08.02),
so the modifier is written into the project the way the GUI saves one: an extra mesh object referenced as a component
of the target object, plus a <part subtype="modifier_part"> entry with its settings in Metadata/model_settings.config.

Placement: Bambu stores each part's mesh centred on its source bounding box (metadata source_offset_x/y/z) and puts it
back with the part matrix. A modifier STL in the same model coordinates as the source STL is shifted by the same
source offset and given the same component transform and part matrix, so it lands exactly where it was modelled.

add_modifiers(in_3mf, out_3mf, {source_stl_name: [(modifier_stl_path, {setting: value})]})
"""
import os, re, shutil, uuid, zipfile
import numpy as np
import trimesh

NS = 'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p"'


def _mesh_xml(oid, v, f):
    vs = "".join(f'<vertex x="{a:.6f}" y="{b:.6f}" z="{c:.6f}"/>' for a, b, c in v)
    ts = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in f)
    return (f'<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" {NS}>\n'
            f' <metadata name="BambuStudio:3mfVersion">1</metadata>\n <resources>\n'
            f'  <object id="{oid}" p:UUID="{uuid.uuid4()}" type="model">\n   <mesh><vertices>{vs}</vertices><triangles>{ts}</triangles></mesh>\n'
            f'  </object>\n </resources>\n <build/>\n</model>\n')


def add_modifiers(in_3mf, out_3mf, mods):
    z = zipfile.ZipFile(in_3mf)
    files = {n: z.read(n) for n in z.namelist()}
    model = files["3D/3dmodel.model"].decode()
    cfg = files["Metadata/model_settings.config"].decode()
    rels = files["3D/_rels/3dmodel.model.rels"].decode()
    used = [int(x) for x in re.findall(r'(?:object id|objectid|part id)="(\d+)"', model + cfg)]
    nid = max(used) + 1
    added = []
    for obj in re.findall(r'<object id="(\d+)">(.*?)</object>', cfg, re.S):
        oid, body = obj
        src = re.search(r'key="source_file" value="([^"]+)"', body).group(1)
        if src not in mods:
            continue
        off = np.array([float(re.search(rf'key="source_offset_{a}" value="([^"]+)"', body).group(1)) for a in "xyz"])
        matrix = re.search(r'key="matrix" value="([^"]+)"', body).group(1)
        comp = re.search(rf'<object id="{oid}"[^>]*>\s*<components>(.*?)</components>', model, re.S).group(1)
        transform = re.search(r'transform="([^"]+)"', comp).group(1)
        for mpath, settings in mods[src]:
            m = trimesh.load(mpath)
            path = f"3D/Objects/modifier_{nid}.model"
            files[path] = _mesh_xml(nid, m.vertices - off, m.faces).encode()
            new_comp = f'    <component p:path="/{path}" objectid="{nid}" p:UUID="{uuid.uuid4()}" transform="{transform}"/>\n'
            model = re.sub(rf'(<object id="{oid}"[^>]*>\s*<components>.*?)(\s*</components>)', lambda k: k.group(1) + "\n" + new_comp.rstrip() + k.group(2), model, count=1, flags=re.S)
            rels = rels.replace("</Relationships>", f' <Relationship Target="/{path}" Id="rel-{nid}" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n</Relationships>')
            sets = "".join(f'      <metadata key="{k}" value="{v}"/>\n' for k, v in settings.items())
            part = (f'    <part id="{nid}" subtype="modifier_part" uuid="{uuid.uuid4()}">\n'
                    f'      <metadata key="name" value="{os.path.splitext(os.path.basename(mpath))[0]}"/>\n'
                    f'      <metadata key="matrix" value="{matrix}"/>\n{sets}'
                    f'      <mesh_stat face_count="{len(m.faces)}" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>\n    </part>\n')
            cfg = re.sub(rf'(<object id="{oid}">.*?)(  </object>)', lambda k: k.group(1) + part + k.group(2), cfg, count=1, flags=re.S)
            added.append((src, os.path.basename(mpath), nid))
            nid += 1
    files["3D/3dmodel.model"] = model.encode(); files["Metadata/model_settings.config"] = cfg.encode()
    files["3D/_rels/3dmodel.model.rels"] = rels.encode()
    tmp = out_3mf + ".tmp"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as w:
        for n, d in files.items():
            w.writestr(n, d)
    shutil.move(tmp, out_3mf)
    return added
