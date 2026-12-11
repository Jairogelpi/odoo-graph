INTERNAL_TOKEN = object()


def is_internal(env):
    return env.context.get("_odoograph_capability_internal") is INTERNAL_TOKEN
