"""Structural public-schema checks, never a claim about live RPC behaviour."""
from pathlib import PurePosixPath
from urllib.parse import unquote

from eos.core.errors import EOSValidationError
from eos.core.json_records import canonical


class CodexSchemaContract:
    SURFACES = {'initialize', 'startup-account', 'config/read', 'experimentalFeature/list',
                'account/read', 'accountSession/list'}

    def verify(self, documents, requirements):
        def refuse():
            raise EOSValidationError('Public schema contract is incomplete or incompatible', 'protocol-error')

        # Deliberately a conservative subset, not a general JSON Schema engine.
        # Ignoring an unknown assertion could turn an impossible/narrowed shape
        # into a compatibility pass. Annotation keywords cannot constrain values.
        annotations = {'title', 'description', '$comment', 'default', 'examples', 'deprecated', 'readOnly', 'writeOnly'}
        assertions = {'type', 'enum', 'properties', 'required', 'items', '$ref', '$defs', 'definitions', '$schema'}
        types = {'object', 'array', 'string', 'boolean', 'null', 'integer', 'number'}

        def validate(node, depth=0):
            if depth > 100 or type(node) is not dict or set(node) - annotations - assertions:
                refuse()
            kind = node.get('type')
            if 'type' in node and (type(kind) is not str or kind not in types):
                refuse()
            if '$schema' in node and node['$schema'] not in (
                    'http://json-schema.org/draft-07/schema#', 'https://json-schema.org/draft/2020-12/schema'):
                refuse()
            if '$ref' in node and (type(node['$ref']) is not str or set(node) - {'$ref'} - annotations):
                refuse()
            if 'properties' in node or 'required' in node:
                if kind != 'object' or type(node.get('properties', {})) is not dict:
                    refuse()
                required = node.get('required', [])
                if (type(required) is not list or any(type(k) is not str for k in required) or
                        len(set(required)) != len(required)):
                    refuse()
                for key, value in node.get('properties', {}).items():
                    if type(key) is not str:
                        refuse()
                    validate(value, depth + 1)
            if 'items' in node:
                if kind != 'array':
                    refuse()
                validate(node['items'], depth + 1)
            for key in ('$defs', 'definitions'):
                if key in node:
                    if type(node[key]) is not dict or any(type(k) is not str for k in node[key]):
                        refuse()
                    for value in node[key].values():
                        validate(value, depth + 1)
            if 'enum' in node:
                values = node['enum']
                if (type(values) is not list or not values or
                        any(type(v) not in (str, int, float, bool, type(None)) for v in values) or
                        len({canonical(v) for v in values}) != len(values)):
                    refuse()
                allowed = {'string': lambda v: type(v) is str, 'boolean': lambda v: type(v) is bool,
                           'null': lambda v: v is None, 'integer': lambda v: type(v) is int,
                           'number': lambda v: type(v) in (int, float)}
                if kind is not None and (kind not in allowed or any(not allowed[kind](v) for v in values)):
                    refuse()

        if type(documents) is not dict or type(requirements) is not dict:
            refuse()
        for doc in documents.values():
            validate(doc)

        def pointer(document, fragment):
            value = document
            if fragment and not fragment.startswith('/'):
                refuse()
            for part in fragment.split('/')[1:]:
                part = unquote(part).replace('~1', '/').replace('~0', '~')
                if isinstance(value, list) and part.isdecimal() and int(part) < len(value):
                    value = value[int(part)]
                elif isinstance(value, dict) and part in value:
                    value = value[part]
                else:
                    refuse()
            return value

        def reference(name, ref):
            if type(ref) is not str or ref.count('#') > 1:
                refuse()
            file, _, fragment = ref.partition('#')
            file = unquote(file)
            if file:
                if ':' in file or '\\' in file or file.startswith('/') or '..' in file.split('/'):
                    refuse()
                name = str(PurePosixPath(name).parent / file)
            if name not in documents:
                refuse()
            target = pointer(documents[name], fragment)
            # A JSON pointer may enter annotation data. Once referenced, that
            # value is a schema and must satisfy exactly the same subset rules.
            validate(target)
            return name, target

        # Validate every reference, including unreachable/gated definitions.
        stack = [(name, doc, 0) for name, doc in documents.items()]
        visited = 0
        while stack:
            name, node, depth = stack.pop()
            visited += 1
            if visited > 100_000 or depth > 100:
                refuse()
            if isinstance(node, dict):
                if '$ref' in node:
                    reference(name, node['$ref'])
                stack.extend((name, v, depth + 1) for v in node.values())
            elif isinstance(node, list):
                stack.extend((name, v, depth + 1) for v in node)

        def resolve(name, node):
            validate(node)
            seen = set()
            while isinstance(node, dict) and '$ref' in node:
                marker = (name, node['$ref'])
                if marker in seen or len(seen) > 64:
                    refuse()
                seen.add(marker)
                # Do not silently ignore constraints alongside a reference.
                if set(node) - {'$ref'} - annotations:
                    refuse()
                name, node = reference(name, node['$ref'])
            return name, node

        if not documents or set(requirements) != self.SURFACES:
            refuse()
        for clauses in requirements.values():
            if not isinstance(clauses, list) or not clauses:
                refuse()
            for clause in clauses:
                if (type(clause) is not dict or set(clause) != {'file', 'pointer', 'type', 'required', 'properties'} or
                        type(clause['file']) is not str or clause['file'] not in documents or
                        type(clause['pointer']) is not str or type(clause['properties']) is not dict or
                        type(clause['required']) is not list or any(type(k) is not str for k in clause['required'])):
                    refuse()
                name, node = resolve(clause['file'], pointer(documents[clause['file']], clause['pointer']))
                if (not isinstance(node, dict) or node.get('type') != clause['type'] or
                        not isinstance(node.get('required', []), list) or
                        set(clause['required']) != set(node.get('required', []))):
                    refuse()
                for key, expected in clause['properties'].items():
                    _, field = resolve(name, node.get('properties', {}).get(key))
                    validate(expected)
                    if (not isinstance(field, dict) or
                            canonical({k: v for k, v in field.items() if k not in annotations}) != canonical(expected)):
                        refuse()
        return sorted(requirements)
