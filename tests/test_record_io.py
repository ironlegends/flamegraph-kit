import io
import tempfile
import unittest

from examples import record_io


class RecordIOTests(unittest.TestCase):
    def test_partial_batch_preserves_record_order_and_stays_bounded(self):
        records = [bytes([i]) * 64 for i in range(129)]
        chunks = []
        record_io.batched(records, chunks.append)
        self.assertEqual([len(chunk) for chunk in chunks], [8192, 64])
        self.assertEqual(b"".join(chunks), b"".join(records))

    def test_counts_real_writes_and_checks_exact_contents(self):
        for size, count, batches in (("small", 16, 1), ("large", 4096, 32)):
            with self.subTest(size=size), tempfile.TemporaryFile(dir=".") as output:
                records = record_io.inputs(size)
                self.assertEqual(len(records), count)
                self.assertTrue(all(len(record) == 64 for record in records))
                self.assertEqual(len(set(records)), count)
                calls = record_io.verify(output, records)
                self.assertEqual(calls, {"A": count, "B": batches})
                output.seek(0)
                self.assertEqual(output.read(), b"".join(records))

    def test_flush_completes_even_the_small_buffered_write(self):
        for method in (record_io.direct, record_io.batched):
            raw = io.BytesIO()
            with io.BufferedWriter(raw, buffer_size=8192) as output:
                record_io.run(method, [b"a" * 64], output.write, output.flush)
                self.assertEqual(raw.getvalue(), b"a" * 64)
