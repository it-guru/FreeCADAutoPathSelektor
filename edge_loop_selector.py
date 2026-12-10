import FreeCAD as App
import FreeCADGui as Gui


def same_edge_by_pts(e1, e2, tol=1e-4):
    p1 = [v.Point for v in e1.Vertexes]
    p2 = [v.Point for v in e2.Vertexes]
    if len(p1) != len(p2) or len(p1) < 2:
        return False
    direct = all(a.distanceToPoint(b) <= tol for a, b in zip(p1, p2))
    reverse = all(a.distanceToPoint(b) <= tol for a, b in zip(p1, reversed(p2)))
    return direct or reverse


def edge_touches_pts(edge, pts, tol=1e-3):
    for v in edge.Vertexes:
        for p in pts:
            if v.Point.distanceToPoint(p) <= tol:
                return True
    return False


def get_edge_plane(edge):
    pts = [v.Point for v in edge.Vertexes]
    all_pts = list(pts)
    try:
        all_pts.append(edge.valueAt((edge.FirstParameter + edge.LastParameter) / 2.0))
    except Exception:
        pass

    if len(all_pts) >= 3:
        p0, p1, p2 = all_pts[0], all_pts[1], all_pts[2]
        n = (p1 - p0).cross(p2 - p0)
        if n.Length > 1e-9:
            n.normalize()
            return p0, n

    if len(pts) >= 2 and (pts[1] - pts[0]).Length > 1e-9:
        d = (pts[1] - pts[0]).normalize()
        for axis in (App.Vector(1, 0, 0), App.Vector(0, 1, 0), App.Vector(0, 0, 1)):
            if abs(d.dot(axis)) < 0.99:
                n = d.cross(axis).normalize()
                return pts[0], n

    return App.Vector(0, 0, 0), App.Vector(0, 0, 1)


def is_edge_on_plane(edge, plane_pos, plane_normal, tol=1e-3):
    test_pts = [v.Point for v in edge.Vertexes]
    try:
        test_pts.append(edge.valueAt((edge.FirstParameter + edge.LastParameter) / 2.0))
    except Exception:
        pass
    return all(abs((p - plane_pos).dot(plane_normal)) <= tol for p in test_pts)


def resolve_target(obj):
    if hasattr(obj, "Profile") and obj.Profile:
        prof = obj.Profile[0] if isinstance(obj.Profile, (list, tuple)) else obj.Profile
        if getattr(prof, "TypeId", "").startswith("Sketcher"):
            return prof
    if hasattr(obj, "Base") and obj.Base and getattr(obj.Base, "TypeId", "").startswith("Sketcher"):
        return obj.Base
    return obj


def get_container(doc, target):
    if not doc:
        return None
    parents = [o for o in doc.Objects if target in getattr(o, "Group", [])]
    body = next((p for p in parents if getattr(p, "TypeId", "") == "PartDesign::Body"), None)
    if body is not None:
        return body
    part = next((p for p in parents if getattr(p, "TypeId", "") == "App::Part"), None)
    return part


def select_connected_loop():
    doc = App.ActiveDocument
    sel_list = Gui.Selection.getSelectionEx()
    tol = 1e-3

    if not doc or not sel_list:
        return

    seeds = []
    for s in sel_list:
        target = resolve_target(s.Object)
        if not hasattr(target, "Shape"):
            continue
        edges = [sub for sub in s.SubObjects if getattr(sub, "ShapeType", "") == "Edge"]
        for e in edges:
            seeds.append((target, e))

    if not seeds:
        return

    _, first_edge = seeds[0]
    plane_pos, plane_normal = get_edge_plane(first_edge)
    results_by_obj = {}

    for target, start_edge in seeds:
        shape = target.Shape
        matched_idx = None

        for idx, edge in enumerate(shape.Edges):
            if same_edge_by_pts(edge, start_edge, tol=1e-4):
                matched_idx = idx
                break

        if matched_idx is None:
            s_pts = [v.Point for v in start_edge.Vertexes]
            best_d = float("inf")
            for idx, edge in enumerate(shape.Edges):
                e_pts = [v.Point for v in edge.Vertexes]
                d = min(ep.distanceToPoint(sp) for ep in e_pts for sp in s_pts)
                if d < best_d:
                    best_d = d
                    matched_idx = idx
            if best_d > tol:
                matched_idx = None

        if matched_idx is None:
            continue

        selected_indices = results_by_obj.setdefault(target, set())
        selected_indices.add(matched_idx)
        is_sketch = getattr(target, "TypeId", "").startswith("Sketcher")

        added = True
        while added:
            added = False
            pts = [v.Point for i in selected_indices for v in shape.Edges[i].Vertexes]
            for idx, edge in enumerate(shape.Edges):
                if idx in selected_indices:
                    continue
                if not is_sketch and not is_edge_on_plane(edge, plane_pos, plane_normal, tol):
                    continue
                if edge_touches_pts(edge, pts, tol=tol):
                    selected_indices.add(idx)
                    added = True

    if results_by_obj:
        Gui.Selection.clearSelection()
        for target, idxs in results_by_obj.items():
            container = get_container(doc, target)
            if hasattr(target, "ViewObject") and not target.ViewObject.Visibility:
                target.ViewObject.Visibility = True

            for i in sorted(idxs):
                edge_name = f"Edge{i + 1}"
                if container is not None:
                    Gui.Selection.addSelection(doc.Name, container.Name, f"{target.Name}.{edge_name}")
                else:
                    Gui.Selection.addSelection(target, edge_name)

        Gui.updateGui()

