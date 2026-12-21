import unittest

from apigee.encryption_utils import (ENCRYPTED_HEADER_BEGIN, ENCRYPTED_HEADER_END, decrypt_with_gpg, encrypt_with_gpg)


class TestEncryptionUtils(unittest.TestCase):
    secret = "password123!"
    plaintext = "Hello, World!"

    def test_gpg_round_trip(self):
        payload = encrypt_with_gpg(self.secret, self.plaintext)
        ciphertext = f"{ENCRYPTED_HEADER_BEGIN}{payload}{ENCRYPTED_HEADER_END}"
        self.assertEqual(decrypt_with_gpg(self.secret, ciphertext), self.plaintext)

    def test_decrypt_with_gpg_encoded_plaintext_none(self):
        result = decrypt_with_gpg(self.secret, None, encoded=True)
        self.assertEqual(result, "")

    def test_decrypt_with_gpg_encoded_plaintext_empty(self):
        result = decrypt_with_gpg(self.secret, "", encoded=True)
        self.assertEqual(result, "")

    def test_decrypt_with_gpg_no_encrypted_header(self):
        result = decrypt_with_gpg(self.secret, self.plaintext)
        self.assertEqual(result, "")


if __name__ == '__main__':
    unittest.main()
