"""Human labels go directly to the controlling terminal, never captured streams."""
import os

from eos.core.errors import EOSValidationError


class PrivateRecognitionDisplay:
    def __enter__(self):
        try:
            self.fd = os.open('/dev/tty', os.O_WRONLY | os.O_NOCTTY)
            if not os.isatty(self.fd):
                os.close(self.fd)
                raise OSError('No controlling terminal')
        except OSError:
            raise EOSValidationError('Private controlling terminal required; no observation attempted', 'unavailable') from None
        return self

    def __call__(self, labels, receipt):
        message = ('\nEOS private account recognition — do not copy these labels into chat or logs.\n'
                   'Account: ' + labels['account'] + '\nWorkspace: ' + labels['workspace'] + '\n'
                   'Observation: ' + receipt['observation_id'] + '\n'
                   'These labels and references came from the same EOS provider observation.\n'
                   'No binding has been applied. Confirm only if both labels identify your intended selection.\n\n')
        try:
            data = message.encode('utf-8')
            while data:
                count = os.write(self.fd, data)
                if count <= 0:
                    raise OSError('Terminal write incomplete')
                data = data[count:]
        except OSError:
            raise EOSValidationError('Recognition display incomplete; observation may be retained; do not retry', 'unavailable') from None

    def __exit__(self, *args):
        os.close(self.fd)
