"""The installed P4 inventory is a required minimum, never a selection filter."""
from pathlib import Path


def collect(doc):
    names = Path(__file__).with_name('p4-installed-features.txt').read_text().splitlines()
    required = set(names)
    if not required or len(required) != len(names):
        raise ValueError('Invalid installed geometry inventory')
    parts = {}
    hidden = []
    for obj in doc.Objects:
        # FreeCAD exposes an aggregate Shape on groups, duplicating child solids.
        if obj.TypeId == 'App::DocumentObjectGroup':
            continue
        if not hasattr(obj, 'Shape'):
            raise ValueError('Unclassified object without geometry: ' + obj.Name)
        shape = obj.Shape
        if shape.isNull():
            raise ValueError('Null geometry: ' + obj.Name)
        parts[obj.Name] = shape
        if not obj.Visibility:
            hidden.append(obj.Name)
    missing = required.difference(parts)
    if missing:
        raise ValueError('Missing installed features: ' + ', '.join(sorted(missing)))
    print('Collision geometry', len(parts), 'hidden included', sorted(hidden), flush=True)
    return parts
