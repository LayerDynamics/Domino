"""Screen cable evidence against the saved assembly. Units are millimetres."""
import math
import re
import xml.etree.ElementTree as ET
from zipfile import ZipFile

# Treat matches as candidates. Split conductors can share a route record.
CANDIDATE = re.compile(r'Lead|Wire|Ribbon|Cable|Harness|Flex|Qwiic|^Link(?!TPU)|^Head12|^DSIPower|^V(in|out)Return|^FFC', re.I)


def shapes(model):
    with ZipFile(model) as archive:
        data = ET.fromstring(archive.read('Document.xml')).find('ObjectData')
        return {o.attrib['name'] for o in data.findall('Object')
                if o.find("./Properties/Property[@name='Shape']") is not None}


def limits(row):
    fields = ('stock_mm','insert_a_mm','insert_b_mm','stiffener_a_mm','stiffener_b_mm',
              'straight_a_mm','straight_b_mm','required_free_mm','reserve_mm',
              'supplier_radius_mm','inside_radius_mm')
    for field in fields:
        v = row.get(field)
        if type(v) not in (int,float) or not math.isfinite(v) or v < 0:
            yield 'missing or invalid ' + field
            return
    free = row['stock_mm'] - row['insert_a_mm'] - row['insert_b_mm']
    if row['required_free_mm'] <= 0 or row['reserve_mm'] <= 0 or free < row['required_free_mm'] + row['reserve_mm']:
        yield 'insufficient relaxed reserve'
    if row['supplier_radius_mm'] <= 0 or row['inside_radius_mm'] < row['supplier_radius_mm']:
        yield 'bend below supplier minimum or missing limit'
    for end in 'ab':
        if row[f'straight_{end}_mm'] + row[f'insert_{end}_mm'] < row[f'stiffener_{end}_mm']:
            yield 'bend enters stiffener ' + end
    for check in ('seating','strain_relief','torsion','clearance','service','motion'):
        if row.get(check) != 'pass':
            yield 'unverified ' + check


def audit(model, revision, routes, valid_source):
    fitted = shapes(model)
    covered = set()
    issues = []
    for key, row in routes.items():
        parts = set(row['objects'])
        if not parts or parts - fitted or parts & covered:
            issues.append(key + ' missing or duplicated cable geometry')
        covered.update(parts)
        if row.get('assembly_sha256') != revision:
            issues.append(key + ' stale cable geometry')
        for source in ('supplier','measurements'):
            if not valid_source(row.get(source,{})):
                issues.append(key + ' missing or changed ' + source)
        issues.extend(key+' '+problem for problem in limits(row))
    candidates = {name for name in fitted if CANDIDATE.search(name)}
    issues.extend(name+' needs cable review' for name in sorted(candidates-covered))
    return dict(assembly_sha256=revision, candidates=sorted(candidates), findings=issues)
