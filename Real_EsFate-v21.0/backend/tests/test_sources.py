from app.sources import _measure_payload, _number, ACS_VARIABLES, normalize_parcel_id


def test_acs_estimates_keep_published_margins_of_error():
    row = {
        "B01003_001E": "1250",
        "B01003_001M": "110",
        "B19013_001E": "58200",
        "B19013_001M": "8400",
        "B25064_001E": "1045",
        "B25064_001M": "95",
        "B25077_001E": "212000",
        "B25077_001M": "18000",
        "B25003_002E": "310",
        "B25003_002M": "42",
        "B25003_003E": "440",
        "B25003_003M": "51",
    }
    measures = _measure_payload(row)
    assert measures["population_total"] == {
        "value": 1250.0,
        "margin_of_error": 110.0,
        "unit": "persons",
    }
    assert measures["median_gross_rent"]["value"] == 1045.0
    assert measures["median_gross_rent"]["margin_of_error"] == 95.0
    assert set(measures) == set(ACS_VARIABLES)


def test_acs_missing_and_sentinel_values_are_not_stored_as_estimates():
    assert _number(None) is None
    assert _number("") is None
    assert _number("-") is None
    assert _number("-666666666") is None
    assert _number("0") == 0.0


def test_acs_missing_moe_does_not_discard_valid_estimate():
    measures = _measure_payload({"B01003_001E": "500", "B01003_001M": "-666666666"})
    assert measures["population_total"]["value"] == 500.0
    assert measures["population_total"]["margin_of_error"] is None


def test_parcel_identifier_accepts_county_alphanumeric_pin():
    assert normalize_parcel_id("0028f00194000000") == "0028F00194000000"


def test_parcel_identifier_rejects_wrong_length_or_punctuation():
    import pytest
    with pytest.raises(ValueError):
        normalize_parcel_id("0028F0019400000")
    with pytest.raises(ValueError):
        normalize_parcel_id("0028F0019400000/")
