from abc import ABC

from construct import *
from weakref import WeakSet
from parser.filetime import ft_to_dt, dt_to_ft


class FTTimestamp(object):
    _instances = WeakSet()

    def __init__(self, value: int = 0):
        self.value = value
        self._instances.add(self)

    @classmethod
    def from_dt(cls, dt):
        return cls(dt_to_ft(dt))

    @classmethod
    def from_construct(cls, construct):
        return cls(construct)

    def time_shift(self, shift_amount):
        if self.value:  # 0-valued timestamps should not be modified and left at zero
            self.value += shift_amount

    def to_dt(self):
        return ft_to_dt(self)

    @classmethod
    def time_shift_all(cls, shift_amount):
        for instance in cls._instances:
            instance.time_shift(shift_amount)

    @classmethod
    def max(cls):
        return max([instance.value for instance in cls._instances])

    @classmethod
    def min(cls):
        return min([instance.value for instance in cls._instances])

    def __repr__(self):
        return f'TS: {ft_to_dt(self.value).strftime("%Y-%m-%d %H:%M:%S")}'


class StringAdapter(Adapter, ABC):
    def _decode(self, obj, context, path):
        return ''.join(obj)

    def _encode(self, obj, context, path):
        # if obj is None: return None
        return [i for i in obj]


class StringDelimiter(Adapter, ABC):
    def _decode(self, obj, context, path):
        return obj[4:-2]

    def _encode(self, obj, context, path):
        # if obj is None: return '.?AV@@'
        return '.?AV' + obj + '@@'


class TSAdapter(Adapter):
    def _decode(self, obj, context, path):
        ts = FTTimestamp(obj)
        return ts

    def _encode(self, obj, context, path):
        return obj.value


String16 = StringAdapter(PrefixedArray(Int32ul, PaddedString(2, 'utf_16_le')))
String8 = StringDelimiter(PascalString(Int32ul, 'utf8'))
TS = TSAdapter


TMReference = Struct(
    'timestamp' / TS(Int64sl),
    'unknown' / Array(4, Int32ul),
    'correlation' / Float64l,
    'unknown2' / Int32ul
)

PatientInfo = Struct(
    Const(b'\x0d\x00\x00\x00'),
    Const(b'.?AVPatient@@'), Const(13, Int32ul), Const(17, Int32ul), Const(b'.?AVPatientInfo@@'), Const(0, Int32ul),
    'nip' / String16,
    'name' / String16,
    'first_name' / String16,
    'middle_initial' / String16,
    'nda' / String16,
    'sex' / String16,
    'race' / String16,
    'attending' / String16,
    'staff' / String16,
    'symptoms' / String16,
    'diagnoses' / String16,
    Const(0, Int32ul),
    'date_of_birth' / TS(Int64sl),
    'folder_name' / String16,
    Const(1, Int32ul),
    Const(0, Int32ul),
    'study_date_time' / TS(Int64ul),
    Const(0, Int32ul),
    Const(0, Int32ul)
)


AnnotationText = Struct(
    'Value' / String16,
    'Color' / Int32ul,
    'Unknown' / Array(6, Int32ul),
    'Font' / String16
)

Annotation = Struct(
    'Class' / String8,
    'Height' / Int32ul,
    'Unknown' / Int32ul,
    'Height2' / Int32ul,
    'Color' / Int32ul,
    'VerticalPosition' / Int32ul,
    'pt1x' / TS(Int64ul),
    'pt1y' / Float64l,
    'pt2x' / TS(Int64ul),
    'pt2y' / Float64l,
    'Tab' / Int32ul,
    'Label' / If(this['Class'] == 'Text', AnnotationText),
    'Channel' / If(this['Class'] == 'ChannelCaliper', Int32ul)
)

RecFile = Struct(
    'id' / Int32ul,
    'file_name' / String16,
    'start_time' / TS(Int64ul),
    'end_time' / TS(Int64ul)
)

Marker = Struct(
    'class_name' / String8,
    'unknown' / Int32ul,
    'id' / Int32ul,
    'unknown2' / Array(3, Int32ul),
    'time' / TS(Int64ul),
    'label' / String16,
    'channel' / Int32ul,
    'correlation' / If(lambda this: this.class_name == 'MapMarkerTM' or this.class_name == 'MapMarkerTMSub', Float64l),
)

IntervalGroup = Struct(
    'markers' / PrefixedArray(Int32ul, Marker),
    'details' / PrefixedArray(Int32ul, LazyBound(lambda: Detail))
)

Detail = Struct(
    'class_name' / String8,
    'unknown' / Int32ul,
    'name' / String16,
    'id' / Int32ul,
    'unknown_2' / Int32ul,
    'data' / Switch(this['class_name'],
        {
            'String': String16,
            'IntervalGroup': IntervalGroup,
            'Interval': Struct('Marker 1' / Marker, 'Marker 2' / Marker, 'Unknown' / Int32ul),
            'GraphicGroup': PrefixedArray(Int32ul, Marker),
            'Number': Struct('Value' / Float64l, 'Unknown' / Array(5, Int32ul)),
            'Formula': String16
        })
)

