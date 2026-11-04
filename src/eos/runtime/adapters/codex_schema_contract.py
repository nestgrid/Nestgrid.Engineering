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
            return name, pointer(documents[name], fragment)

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
            seen = set()
            while isinstance(node, dict) and '$ref' in node:
                marker = (name, node['$ref'])
                if marker in seen or len(seen) > 64:
                    refuse()
                seen.add(marker)
                # Do not silently ignore constraints alongside a reference.
                if set(node) - {'$ref', 'description', 'title'}:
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
                        clause['file'] not in documents):
                    refuse()
                name, node = resolve(clause['file'], pointer(documents[clause['file']], clause['pointer']))
                if (not isinstance(node, dict) or node.get('type') != clause['type'] or
                        not isinstance(node.get('required', []), list) or
                        not set(clause['required']) <= set(node.get('required', []))):
                    refuse()
                for key, expected in clause['properties'].items():
                    _, field = resolve(name, node.get('properties', {}).get(key))
                    if not isinstance(field, dict) or any(canonical(field.get(k)) != canonical(v) for k, v in expected.items()):
                        refuse()
        return sorted(requirements)
