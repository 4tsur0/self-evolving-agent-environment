def first(text):
    tags = [x.strip() for x in text.split(",") if x.strip()]
    return tags[0] if tags else None


def count(text):
    return len([x.strip() for x in text.split(",") if x.strip()])
