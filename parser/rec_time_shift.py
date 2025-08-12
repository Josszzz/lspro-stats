import os


def time_shift_rec(filename: str, shift_amount):
    """
    This function applies a time shift on the time stamps in the rec files to ensure anonymity
    :param filename:filename of input file
    :param shift_amount: offset to apply (filetime format = hundreds of nanoseconds)
    :return:
    """
    with open(filename, 'r+b') as file:
        def read(n_bytes):  # Read as integer and copy data
            _bytes = file.read(n_bytes)
            return int.from_bytes(_bytes, 'little', signed=False)

        def ts_modify():  # Read and copy timestamp after applying an offset
            _bytes = file.read(8)
            ts_value = int.from_bytes(_bytes, 'little', signed=True)
            if ts_value > 0:
                ts_value += shift_amount

            if ts_value < 0:
                print('ERROR: computed timestamp value is less than 0.')
            file.seek(-8, 1)
            file.write(ts_value.to_bytes(8, 'little', signed=True))

        # Parse and copy as we go along
        file.seek(12)  # Header

        # Sections:
        while True:
            # Section type and length
            section_type = read(4)
            section_length = read(4)
            if not section_type or not section_length:
                break

            if section_type == 2:  # Subpart section, potential multiple timestamps to correct
                subpart_type = read(4)
                if subpart_type == 14:  # Signal subpart, potential timestamps to correct
                    data_amount = read(4)
                    file.seek(data_amount * 12, 1)
                    for i in range((section_length - 8 - (data_amount * 12)) // 24):
                        # Time stamps are here
                        file.seek(8, 1)
                        ts_modify()
                        ts_modify()
                else:
                    file.seek(section_length - 4, 1)

            elif section_type == 8:  # Record info, timestamps need adjusting
                file.seek(8, 1)
                ts_modify()
                file.seek(section_length - 16, 1)

            else:
                # Other sections just need copy
                file.seek(section_length, 1)


class RecShiftReader:
    def __init__(self, filename: str, shift_amount: int, ensure_even=False):
        self.filename = filename
        self.shift_amount = shift_amount
        self._file = None
        self._num_bytes = 0
        self._i = 0
        self._spillover = b''
        self._mv_buffer = None
        self._filler = None
        self.done = False
        self.ensure_even = ensure_even

    def __enter__(self):
        self._file_length = os.path.getsize(self.filename)
        self._file = open(self.filename, 'rb')
        self._num_bytes = 0
        self._i = 0
        self._spillover = b''
        self._mv_buffer = None
        self._filler = self._get_buffer()
        self.done = False
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self._file.close()
        self._file = None

    def read(self, num_bytes):
        if num_bytes < 8:
            raise ValueError('Number of bytes to read must be at least 8')
        num_bytes = min(num_bytes, self._file_length - self._file.tell())
        if self.ensure_even and num_bytes % 2:
            num_bytes += 1
        if num_bytes == 0:
            self.done = True
            return bytearray()
        buffer = bytearray(b'\x00' * (num_bytes + 32))
        self._mv_buffer = memoryview(buffer)
        self._num_bytes = num_bytes
        self._i = len(self._spillover)
        self._mv_buffer[:len(self._spillover)] = self._spillover
        next(self._filler)
        output = self._mv_buffer[:num_bytes]
        self._spillover = self._mv_buffer[num_bytes:self._i]
        return output

    def _get_buffer(self):
        def increment(n):
            self._i += n
            if self._i >= self._num_bytes:
                return True
            return False

        def l_copy(n):
            nonlocal increment
            while n > self._num_bytes - self._i:
                m = self._num_bytes - self._i
                self._file.readinto(self._mv_buffer[self._i:self._i + m])
                self._i += m
                n -= m
                yield
            self._file.readinto(self._mv_buffer[self._i:self._i + n])
            self._i += n
            if self._i >= self._num_bytes:
                yield

        def read_copy():  # Read as integer and copy data
            nonlocal increment
            self._file.readinto(self._mv_buffer[self._i:self._i + 4])
            res = int.from_bytes(self._mv_buffer[self._i:self._i + 4], 'little', signed=False)
            return res, increment(4)

        def ts_copy():  # Read and copy timestamp after applying an offset
            nonlocal increment
            _bytes = self._file.read(8)
            ts_value = int.from_bytes(_bytes, 'little', signed=True)
            if ts_value > 0:
                ts_value += self.shift_amount
            if ts_value < 0:
                print('ERROR: computed timestamp value is less than 0.')
            self._mv_buffer[self._i:self._i + 8] = ts_value.to_bytes(8, 'little', signed=True)
            return increment(8)

        # Read header
        yield from l_copy(12)

        # Sections:
        while self._i < self._num_bytes:
            # Section type and length
            section_type, y = read_copy()
            if y:
                yield
            section_length, y = read_copy()
            if y:
                yield

            if not section_type or not section_length:
                yield

            if section_type == 2:  # Subpart section, potential multiple timestamps to correct
                subpart_type, y = read_copy()
                if y:
                    yield
                if subpart_type == 14:  # Signal subpart, potential timestamps to correct
                    data_amount, y = read_copy()
                    if y:
                        yield
                    yield from l_copy(data_amount * 12)
                    for i in range((section_length - 8 - (data_amount * 12)) // 24):
                        # Time stamps are here
                        yield from l_copy(8)
                        if ts_copy():
                            yield
                        if ts_copy():
                            yield
                else:
                    yield from l_copy(section_length - 4)

            elif section_type == 8:  # Record info, timestamps need adjusting
                yield from l_copy(8)
                if ts_copy():
                    yield
                yield from l_copy(section_length - 16)

            else:
                # Other sections just need copy
                yield from l_copy(section_length)
