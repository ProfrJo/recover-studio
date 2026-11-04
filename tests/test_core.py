import tempfile
import unittest
from pathlib import Path
from recover_studio.core import ScanJob,build_command,validate_job,recovered_files

class RecoveryTests(unittest.TestCase):
    def test_command_and_safe_validation(self):
        with tempfile.TemporaryDirectory() as root:
            p=Path(root);src=p/'example.img';src.write_bytes(b'0'*8192)
            dest=p/'output';dest.mkdir()
            job=ScanJob(src,dest,'Fotografías')
            command=build_command(Path('photorec.exe'),job)
            self.assertIn('jpg,enable',command[-1]);self.assertIn('everything,disable',command[-1])
            self.assertEqual(validate_job(job)[0], src.resolve())
    def test_invalid_extension(self):
        with tempfile.TemporaryDirectory() as root:
            p=Path(root);s=p/'not_image.txt';s.write_bytes(b'0'*8192)
            with self.assertRaises(ValueError):validate_job(ScanJob(s,p))
    def test_results(self):
        with tempfile.TemporaryDirectory() as root:
            p=Path(root);d=p/'recup_dir.1';d.mkdir();(d/'a.jpg').write_bytes(b'abcd')
            self.assertEqual(len(recovered_files(p)),1)
if __name__=='__main__':unittest.main()
