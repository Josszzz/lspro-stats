from enum import Enum


class Sex(Enum):
    MALE = ('M', 'Male')
    FEMALE = ('F', 'Female')
    UNSPECIFIED = ('O', 'Unspecified')

    @property
    def dicom(self):
        return self.value[0]

    @property
    def bard(self):
        return self.value[1]

    @classmethod
    def from_dicom(cls, value):
        if not value:
            return Sex.UNSPECIFIED
        for s in cls:
            if s.value[0] == value:
                return s
        raise ValueError(f'Invalid DICOM sex value {value}')

    @classmethod
    def from_bard(cls, value):
        if not value:
            return Sex.UNSPECIFIED
        for s in cls:
            if s.value[1] == value:
                return s
        raise ValueError(f'Invalid Bard sex value {value}')
