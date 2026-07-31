import datetime
from typing import Generator
from materialsdb.classes import (
    TDateTime,
    TLocalizedString,
    Mimetype,
    Webinfo,
    ISO639_1,
    Materials,
    Material,
    Layer,
)


def date_from_xml(days: float) -> datetime.datetime:
    """Convert days since 30.12.1899 which is materialsdb xml convention to datetime"""
    return datetime.datetime(1899, 12, 30) + datetime.timedelta(days=days)


def date_to_xml(date: datetime.datetime) -> float:
    """Convert datetime to days since 30.12.1899 which is materialsdb xml convention
    >>> datetime.timedelta(days=1).total_seconds()
    86400.0"""
    return (
        date - datetime.datetime(1899, 12, 30, tzinfo=datetime.timezone.utc)
    ).total_seconds() / 86400


def new_tdatetime():
    return TDateTime(date_to_xml(datetime.datetime.now(datetime.timezone.utc)))


def get_materials(
    materials: Materials, country: str, include_outdated=False
) -> Generator[Material, None, None]:
    for material in materials.material:
        if include_outdated:
            yield material
            continue
        material_countries = getattr(
            getattr(material.information, "countries", ()), "country", ()
        )
        if not material_countries:
            yield material
            continue
        current_datetime = date_to_xml(datetime.datetime.now(tz=datetime.timezone.utc))
        for material_country in material_countries:
            # A `country` element without a name applies to every country.
            if material_country.name and material_country.name != country:
                continue
            selling_from = material_country.sellingfrom
            selling_until = getattr(material_country, "sellinguntil", None) or 10 ** 66
            if selling_from < current_datetime < selling_until:
                yield material
                break


def get_localized(values, lang, default):
    """Return the value for `lang`, else the language neutral one, else `default`.

    The requested language has to win over the language neutral value: in
    materialsdb files the neutral `<name>` is written first, before the
    translations, so a single pass that accepts both returns the neutral value
    every time and translations are never reachable."""
    for value in values:
        if value.lang == lang:
            return value
    for value in values:
        if not value.lang:
            return value
    return default


def get_material_name(material: Material, lang: str) -> TLocalizedString:
    return get_localized(
        material.information.names.name, lang, TLocalizedString("")
    )


def get_material_description(material: Material, lang: str) -> TLocalizedString:
    explanations = getattr(material.information, "explanations", None)
    return get_localized(
        getattr(explanations, "explanation", ()), lang, TLocalizedString("")
    )


def get_material_webinfo(material: Material, lang: str) -> Webinfo:
    webinfos = getattr(material.information, "webinfos", None)
    return get_localized(
        getattr(webinfos, "webinfo", ()),
        lang,
        Webinfo(Mimetype(""), "", "", lang=ISO639_1(lang)),
    )


def get_material_layers(material: Material) -> Generator[Layer, None, None]:
    for layer in getattr(getattr(material, "layers", ()), "layer", ()):
        yield layer


def get_by_country(values, country):
    for value in values:
        if value.country == country:
            return value
    for value in values:
        if value.country is None:
            return value
