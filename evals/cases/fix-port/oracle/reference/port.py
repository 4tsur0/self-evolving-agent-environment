def port(value):
    if value is None:
        return 8080
    if isinstance(value, str) and value.isascii() and value.isdecimal():
        value = int(value.lstrip("0") or "0")
    if type(value) is not int or not 0 <= value <= 65535:
        raise ValueError(value)
    return value
