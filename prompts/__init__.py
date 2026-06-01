from . import v1, v2, v3, v4, v5

def get_prompts(version):
    if version == "v1":
        return v1
    elif version == "v2":
        return v2
    elif version == "v3":
        return v3
    elif version == "v4":
        return v4
    elif version == "v5":
        return v5
    else:
        raise ValueError("Invalid prompt version")