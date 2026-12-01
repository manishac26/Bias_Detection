import json
from pathlib import Path

def test_manifest_exists():
    p = Path('data/pilot/collection_manifest.json')
    assert p.exists()
    data = json.loads(p.read_text())
    assert 'entries' in data

def test_source_register_exists():
    p = Path('docs/ANNOTATION_SOURCE_REGISTER.md')
    assert p.exists()

def test_protocol_exists():
    p = Path('docs/ORIGINAL_SCENARIO_PROTOCOL.md')
    assert p.exists()

def test_collection_spec_exists():
    p = Path('docs/SCENARIO_COLLECTION_SPEC.md')
    assert p.exists()

def test_agreement_exists():
    p = Path('docs/SCENARIO_CONTRIBUTION_AGREEMENT.md')
    assert p.exists()

def test_template_has_provenance_fields():
    p = Path('docs/templates/annotation_template.jsonl')
    assert p.exists()
    content = p.read_text()
    for f in ['example_id', 'source', 'source_id', 'group_id', 'license']:
        assert f in content
