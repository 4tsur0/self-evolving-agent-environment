def parse(text):
    return [x.strip() for x in text.split(",") if x.strip()]


def first(text):
    tags = parse(text)
    return tags[0] if tags else None


def count(text):
    return len(parse(text))
