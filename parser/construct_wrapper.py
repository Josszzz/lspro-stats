from abc import ABC
from construct import *
from dataclasses import dataclass, field
from numbers import Number
from parser.constructs import (StringAdapter, StringDelimiter, TSAdapter, FTTimestamp)
import os
import typing


def _subcon_child(self):
    try:
        return self.subcon.__construct_child__()
    except AttributeError:
        return self.subcon


Transformed.__construct_child__ = _subcon_child
Renamed.__construct_child__ = _subcon_child


def _focused_seq_child(self):
    try:
        return self.subcons[1].__construct_child__()
    except AttributeError:
        return self.subcons[1]


FocusedSeq.__construct_child__ = _focused_seq_child


class ConversionType:
    """
    This class handles conversion between types from a Construct definition (subcon) to a standard python type
    """
    def __init__(self, eq_class: typing.Any = 'typing.Any', default=None, default_factory=None):
        self.eq_class = eq_class
        self.default = default
        self.default_factory = default_factory

    def get_field_args(self):
        if self.default is not None:
            return {'default': self.default}
        if self.default_factory is not None:
            return {'default_factory': self.default_factory}
        return {'default_factory': lambda: None}

    @classmethod
    def not_implemented(cls, in_class):
        print(f'Conversion from class {in_class} is not implemented')
        return cls()


Array.__construct_converter__ = ConversionType(eq_class=list, default_factory=list)
Struct.__construct_converter__ = ConversionType(eq_class=dict, default_factory=dict)
StringAdapter.__construct_converter__ = ConversionType(eq_class=str, default='')
FormatField.__construct_converter__ = ConversionType(eq_class=Number, default=0)
StringDelimiter.__construct_converter__ = ConversionType(eq_class=str, default='')
TSAdapter.__construct_converter__ = ConversionType(eq_class=FTTimestamp, default=FTTimestamp())
IfThenElse.__construct_converter__ = ConversionType()
Switch.__construct_converter__ = ConversionType()


class CAdapter(Adapter, ABC):  # Wrapper class for Class Adapters
    pass


def wrapper(cls):
    construct_def = getattr(cls, 'construct', None)
    default_args = getattr(cls, '_default', {})
    default_factory_args = getattr(cls, '_default_factory', {})
    if construct_def is None or not isinstance(construct_def, Struct):
        raise ValueError('Invalid input class - must contain valid structure in \'construct\' attribute')

    # Get the subconstructs
    sub_constructs = construct_def.subcons
    attributes = {i.name: getattr(i, '__construct_child__', lambda: i)() for i in sub_constructs if not i.flagbuildnone}

    # Create the attributes
    class_annotations = getattr(cls, '__annotations__', {})
    for (k, v) in attributes.items():
        converter = getattr(v, '__construct_converter__', None)
        if converter is None:
            converter = ConversionType.not_implemented(v)

        if k in default_args:
            setattr(cls, k, default_args[k])
        elif k in default_factory_args:
            setattr(cls, k, default_factory_args[k]())
        else:
            setattr(cls, k, field(**converter.get_field_args()))
        class_annotations[k] = converter.eq_class

    # Create the data class
    try:
        delattr(cls, '_default')
    except AttributeError:
        pass
    try:
        delattr(cls, '_default_factory')
    except AttributeError:
        pass
    setattr(cls, '__annotations__', class_annotations)
    cls = dataclass(cls)
    setattr(cls, '__construct__', construct_def)
    setattr(cls, '_foldername', None)
    setattr(cls, '_filename', None)

    # Create the Adapter
    class _CAdapter(CAdapter, ABC):
        __construct_converter__ = ConversionType(eq_class=cls, default_factory=cls)

        def _transform_iterate(self, data):
            if isinstance(data, ListContainer):
                data = [self._transform_iterate(i) for i in data]
            elif isinstance(data, Container):
                data = {_k: self._transform_iterate(_v) for _k, _v in data.items() if not _k.startswith('_')}

            return data

        def __construct_child__(self):
            return self

        def _decode(self, obj, context, path):
            args = {_k: self._transform_iterate(_v) for _k, _v in obj.items() if not _k.startswith('_')}
            return cls(**args)

        def _encode(self, obj, context, path):
            return obj.__dict__

    setattr(cls, 'Adapter', _CAdapter)

    # Append the adapter to the structure
    setattr(cls, 'C', _CAdapter(construct_def))

    # Add methods to build and to parse
    def build(self):
        return self.C.build(self)

    def build_file(self, filename):
        return self.C.build_file(self, filename)

    def parse(data):
        return cls.C.parse(data)

    def parse_file(filename):
        cls._foldername, cls._filename = os.path.split(filename)
        return cls.C.parse_file(filename)

    setattr(cls, 'build', build)
    setattr(cls, 'build_file', build_file)
    setattr(cls, 'parse', parse)
    setattr(cls, 'parse_file', parse_file)

    return cls
