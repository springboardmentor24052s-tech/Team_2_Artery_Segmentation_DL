import unittest

from app.core.security import (
    hash_password,
    hash_refresh_token,
    verify_password,
)


class SecurityTests(unittest.TestCase):
    def test_password_hash_is_salted_and_verifies(self):
        first_hash = hash_password("local-test-password")
        second_hash = hash_password("local-test-password")
        self.assertNotEqual(first_hash, second_hash)
        self.assertTrue(verify_password("local-test-password", first_hash))
        self.assertFalse(verify_password("wrong-password", first_hash))
        self.assertNotIn("local-test-password", first_hash)

    def test_refresh_tokens_are_stored_as_one_way_hashes(self):
        token = "random-refresh-token-value"
        self.assertNotEqual(hash_refresh_token(token), token)
        self.assertEqual(len(hash_refresh_token(token)), 64)


if __name__ == "__main__":
    unittest.main()
