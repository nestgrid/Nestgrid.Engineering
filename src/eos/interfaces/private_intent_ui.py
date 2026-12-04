"""No-echo declarations and necessary presentation on the controlling terminal only."""
import os
import termios

from eos.core.errors import EOSValidationError
from eos.runtime.adapters.codex_predeclared_intent import PredeclaredIntent, ORIGIN, ACKNOWLEDGEMENT


class PrivateIntentUI:
    def __enter__(self):
        self.fd = None
        try:
            self.fd = os.open('/dev/tty', os.O_RDWR | os.O_NOCTTY)
            if not os.isatty(self.fd):
                raise OSError()
            termios.tcgetattr(self.fd)  # Establish no-echo support before collection.
        except (OSError, termios.error):
            if self.fd is not None:
                os.close(self.fd)
            raise EOSValidationError('Private no-echo terminal unavailable; no observation attempted', 'unavailable') from None
        return self

    def _write(self, text):
        data = text.encode('utf-8')
        while data:
            count = os.write(self.fd, data)
            if count <= 0:
                raise OSError()
            data = data[count:]

    def _read(self, prompt):
        original = termios.tcgetattr(self.fd)
        masked = list(original)
        masked[3] &= ~termios.ECHO
        try:
            termios.tcsetattr(self.fd, termios.TCSAFLUSH, masked)
            self._write(prompt)
            data = bytearray()
            while len(data) <= 4096:
                value = os.read(self.fd, 1)
                if not value:
                    raise OSError()
                if value in (b'\n', b'\r'):
                    self._write('\n')
                    return data.decode('utf-8')
                data.extend(value)
            raise OSError()
        finally:
            termios.tcsetattr(self.fd, termios.TCSAFLUSH, original)

    def declaration(self):
        try:
            self._write('\nDeclare intent privately BEFORE any provider collection.\n'
                'Supply only a provider-native workspace ID you already know independently.\n'
                'Do not copy newly displayed references, EOS hashes or any historical opaque proposal.\n'
                'EOS provides no verified acquisition route for an unknown workspace ID.\n'
                'If the independent mapping is unavailable, leave it blank; collection will not occur.\n')
            email = self._read('Intended account email (hidden): ')
            workspace = self._read('Independently known provider-native workspace ID (hidden): ')
            ack = self._read('Type "' + ACKNOWLEDGEMENT + '" to acknowledge prior independent knowledge: ')
            return PredeclaredIntent(email, workspace, origin=ORIGIN, acknowledged=ack == ACKNOWLEDGEMENT)
        except (OSError, UnicodeError, termios.error):
            raise EOSValidationError('Private declaration unavailable; no observation attempted', 'unavailable') from None

    def __call__(self, labels, receipt):
        try:
            self._write('\nEOS private declared-intent match; do not copy private values into logs or chat.\n'
                'Account: ' + labels['account'] + '\nSelected provider-native workspace ID: ' +
                labels['workspace_reference'] + '\nWorkspace name: ' + (labels['workspace'] or 'unavailable') +
                '\nObservation: ' + receipt['observation_id'] + '\n'
                'The predeclared email and independently known workspace ID matched newly collected local metadata.\n'
                'Membership was read from cache; no fresh server-membership or human-authentication claim.\n'
                'No binding applied. Later explicit exact-proposal confirmation is required.\n\n')
        except OSError:
            raise EOSValidationError('Private presentation incomplete; no proposal; do not retry', 'unavailable') from None

    def __exit__(self, *args):
        os.close(self.fd)
