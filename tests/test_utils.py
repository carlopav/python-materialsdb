import datetime
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent / "src"))
from materialsdb import cache, utils
from materialsdb.serialiser import XmlDeserialiser, get_xml_schema

NOW = datetime.datetime.now(datetime.timezone.utc)
PAST = utils.date_to_xml(NOW - datetime.timedelta(days=365))
GONE = utils.date_to_xml(NOW - datetime.timedelta(days=1))

# Deliberately mirrors what producers publish: the language neutral <name>
# comes first and the translations follow it.
MATERIALS_XML = f"""<?xml version="1.0" encoding="UTF-8"?>
<materials xmlns="http://www.materialsdb.org"
           company="Test" companyid="11111111-2222-3333-4444-555555555555"
           ver="1" crd="{PAST}" verXML="3">
  <material id="00000000-0000-0000-0000-000000000001" type="simple">
    <information group="Air">
      <names>
        <name>Lame d'air</name>
        <name lang="de">Luftschicht</name>
        <name lang="it">Intercapedine</name>
      </names>
      <explanations>
        <explanation lang="de">Erklaerung</explanation>
      </explanations>
    </information>
  </material>
  <material id="00000000-0000-0000-0000-000000000002" type="simple">
    <information group="Masonry">
      <names>
        <name lang="it">Solo in Svizzera</name>
      </names>
      <countries>
        <country name="CH" sellingfrom="{PAST}"/>
      </countries>
    </information>
  </material>
  <material id="00000000-0000-0000-0000-000000000003" type="simple">
    <information group="Masonry">
      <names>
        <name lang="it">Anche in Italia</name>
      </names>
      <countries>
        <country name="CH" sellingfrom="{PAST}"/>
        <country name="IT" sellingfrom="{PAST}"/>
      </countries>
    </information>
  </material>
  <material id="00000000-0000-0000-0000-000000000004" type="simple">
    <information group="Masonry">
      <names>
        <name lang="it">Fuori produzione</name>
      </names>
      <countries>
        <country name="IT" sellingfrom="{PAST}" sellinguntil="{GONE}"/>
      </countries>
    </information>
  </material>
  <sig ver="0">none</sig>
  <publickey ver="0">none</publickey>
</materials>
"""


def source(tmp_path):
    xml_path = tmp_path / "materials.xml"
    xml_path.write_text(MATERIALS_XML, encoding="utf-8")
    return XmlDeserialiser().from_xml(str(xml_path))


def test_schema_is_installed_next_to_the_package():
    """The XSD is loaded by XmlDeserialiser.__init__, so a distribution that
    does not ship it cannot parse anything at all."""
    assert Path(get_xml_schema()).exists()


def test_get_material_name_prefers_the_requested_language(tmp_path):
    material = source(tmp_path).material[0]
    assert utils.get_material_name(material, "it") == "Intercapedine"
    assert utils.get_material_name(material, "de") == "Luftschicht"


def test_get_material_name_falls_back_to_the_neutral_name(tmp_path):
    material = source(tmp_path).material[0]
    assert utils.get_material_name(material, "en") == "Lame d'air"


def test_get_material_description_without_match_is_empty(tmp_path):
    material = source(tmp_path).material[0]
    assert utils.get_material_description(material, "it") == ""
    assert utils.get_material_description(material, "de") == "Erklaerung"


def test_get_materials_filters_on_country(tmp_path):
    materials = source(tmp_path)
    italian = [str(utils.get_material_name(m, "it")) for m in utils.get_materials(materials, "IT")]
    swiss = [str(utils.get_material_name(m, "it")) for m in utils.get_materials(materials, "CH")]
    # No <countries> at all means available everywhere.
    assert italian == ["Intercapedine", "Anche in Italia"]
    assert swiss == ["Intercapedine", "Solo in Svizzera", "Anche in Italia"]


def test_get_materials_include_outdated(tmp_path):
    materials = source(tmp_path)
    assert len(list(utils.get_materials(materials, "IT", include_outdated=True))) == 4


def test_require_update_compares_versions_numerically():
    # The index stores numbers in XML attributes; compared as strings "9"
    # sorts after "41" and a real update is missed.
    cached = {"LastKnownDate": "44664", "KnownVersion": "9"}
    newer = {"LastKnownDate": "44664", "KnownVersion": "41"}
    assert cache.require_update(cached, newer) is True
    assert cache.require_update(newer, cached) is False
