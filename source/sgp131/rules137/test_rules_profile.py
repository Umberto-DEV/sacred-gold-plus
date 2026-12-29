from pathlib import Path
import subprocess
import tempfile
import unittest

HERE = Path(__file__).resolve().parent


class Profile(unittest.TestCase):
    def test_profile(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp) / 'profile'
            subprocess.run(['clang','-std=c11','-Wall','-Wextra','-Werror',
                            '-include','rules_profile.h','test_profile.c','-o',exe],
                           cwd=HERE, check=True)
            subprocess.run([exe], check=True)


if __name__ == '__main__':
    unittest.main()
