from app.masking import mask_sensitive


def test_masks_top_level_sensitive_key():
    result = mask_sensitive({"password": "s3cr3t", "username": "alice"})
    assert result["password"] == "**REDACTED**"
    assert result["username"] == "alice"


def test_masks_nested_sensitive_key():
    result = mask_sensitive({"user": {"credit_card": "4111111111111111", "name": "Bob"}})
    assert result["user"]["credit_card"] == "**REDACTED**"
    assert result["user"]["name"] == "Bob"


def test_masks_inside_list():
    result = mask_sensitive([{"ssn": "123-45-6789"}, {"ssn": "000-00-0000"}])
    assert result[0]["ssn"] == "**REDACTED**"
    assert result[1]["ssn"] == "**REDACTED**"


def test_case_insensitive_key_matching():
    result = mask_sensitive({"PASSWORD": "abc", "Token": "xyz"})
    assert result["PASSWORD"] == "**REDACTED**"
    assert result["Token"] == "**REDACTED**"


def test_non_sensitive_data_unchanged():
    data = {"email": "user@example.com", "age": 30, "active": True}
    assert mask_sensitive(data) == data


def test_empty_dict():
    assert mask_sensitive({}) == {}


def test_none_value_not_masked():
    result = mask_sensitive({"username": None})
    assert result["username"] is None
