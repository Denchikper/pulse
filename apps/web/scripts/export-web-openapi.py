"""Export the FastAPI operations used by the console and their dependencies."""

import json

from pulse_api.main import create_app

source = create_app().openapi()
paths = {
    "/admin/v1/auth/browser/login": "post",
    "/admin/v1/auth/browser/logout": "post",
    "/admin/v1/auth/me": "get",
    "/admin/v1/devices": "get",
    "/admin/v1/devices/summary": "get",
    "/admin/v1/devices/{device_id}": "get",
}
document = {
    "openapi": source["openapi"],
    "info": source["info"],
    "paths": {path: {method: source["paths"][path][method]} for path, method in paths.items()},
    "components": {},
}


def include_dependencies(value):
    if isinstance(value, dict):
        for reference in (value.get("$ref"), *(value.get("security") or [])):
            if isinstance(reference, str) and reference.startswith("#/components/"):
                group, name = reference.split("/")[2:]
                include_component(group, name)
            elif isinstance(reference, dict):
                for name in reference:
                    include_component("securitySchemes", name)
        for child in value.values():
            include_dependencies(child)
    elif isinstance(value, list):
        for child in value:
            include_dependencies(child)


def include_component(group, name):
    section = document["components"].setdefault(group, {})
    if name not in section:
        section[name] = source["components"][group][name]
        include_dependencies(section[name])


include_dependencies(document["paths"])
print(json.dumps(document, indent=2))
