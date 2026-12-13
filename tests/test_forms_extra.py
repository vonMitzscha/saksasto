from saksasto.forms_extra import canonical, nominal_spec, split_compound, verb_spec


def test_split_by_components_and_suffix():
    known = {"kauppa", "kirja", "talo"}
    forms = {"kirjan"}
    assert split_compound("kirjakauppa", known, forms, ["kirja", "kauppa"]) == ("kirja", "kauppa")
    assert split_compound("kirjakauppa", known, forms, None) == ("kirja", "kauppa")
    assert split_compound("kirjankauppa", known, forms, None) == ("kirjan", "kauppa")   # genitive joint
    assert split_compound("xyzkauppa", known, forms, None) is None                     # implausible joint
    assert split_compound("EU-talo", known, forms, None) == ("EU-", "talo")


def test_canonical_fixes_shifted_headers():
    assert canonical(["inessive", "second-person"]) == {"infinitive-ii", "inessive", "active"}
    assert canonical(["illative", "third-person"]) == {"infinitive-iii", "illative", "active"}
    assert canonical(["first-person", "nominative", "singular", "singular-possessive"]) is None


def test_specs_cover_core():
    assert len(nominal_spec("NOUN")) == 27          # 14 cases sg/pl, comitative plural only
    feats = [frozenset(t) for _, t in verb_spec()]
    assert frozenset({"indicative", "past", "first-person", "singular"}) in feats
    assert frozenset({"indicative", "present", "passive"}) in feats


def test_numerals_not_compounded():
    from saksasto.forms_extra import COMPOUNDABLE
    assert "num" not in COMPOUNDABLE
