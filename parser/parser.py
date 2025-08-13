from parser.filetime import *
import parser.constructs as constructs
from parser.construct_wrapper import wrapper 
from construct import *
import gc
from uuid import uuid4
import re
from copy import deepcopy 
from parser.rec_time_shift import RecShiftReader, time_shift_rec

import logging
logger = logging.getLogger('lspro-deid')


@wrapper
class RecFile:
    construct = Struct(
        'id' / Int32ul,
        'file_name' / constructs.String16,
        'start_time' / constructs.TS(Int64ul),
        'end_time' / constructs.TS(Int64ul)
    )

    def time_shift(self, shift_amount):
        """
        Shift the files in time
        :param shift_amount: Timestamp shift (hundreds of nanoseconds)
        :return:
        """
        # Modify file name
        old_dt = datetime.strptime(self.file_name[0:13], '%Y%m%d-%H%M')
        new_date_time = old_dt + ft_to_dt_delta(shift_amount)
        self.file_name = new_date_time.strftime('%Y%m%d-%H%M') + self.file_name[13:]

        # Modify time stamps
        self.start_time: constructs.FTTimestamp
        self.start_time.time_shift(shift_amount)
        self.end_time.time_shift(shift_amount)


@wrapper
class PatientInfo:
    construct = constructs.PatientInfo

    def __post_init__(self):
        self._study_name = None
        self.parse_folder_name()

    @staticmethod
    def dicom_elements(cls):
        """
        Return the dicom element names that are used
        :param cls:
        :return:
        """
        return ['PatientName', 'PatientBirthDate', 'PatientID', 'AccessionNumber', 'PatientSex', 'EthnicGroup',
                'AdmittingDiagnosesDescription', 'ReasonForVisit', 'PerformingPhysicianName', 'StudyDescription',
                'StudyDate', 'StudyTime']

    def full_name(self):
        """
        Return patient full name (constructed from first and last names)

        :return:
        """
        return self.name + ', ' + self.first_name

    def parse_folder_name(self):
        """
        Parse folder name to extract the study name

        :return:
        """
        study = re.findall(r'{([\w ]+)}', self.folder_name)
        if study:
            self._study_name = study[0]
        else:
            self._study_name = None

    @property
    def study_name(self):
        return self._study_name

    @study_name.setter
    def study_name(self, value):
        try:
            self._study_name = ''.join([c for c in value if c.isalpha() or c.isdigit() or c == ' ']).rstrip()
        except TypeError:
            self._study_name = ''

    @classmethod
    def anonymous(cls):
        """
        Generate an anonymous patient information object with standard fields.
        :return:
        """
        nip = str(uuid4())
        return cls(name='Dupond', first_name='Jean', attending='René-Théophile-Hyacinthe Laennec', sex='Unspecified',
                   race='Unspecified', nip=nip, date_of_birth=constructs.FTTimestamp(125911584000000000),
                   folder_name=f'Anonymized Data [{nip}]')


@wrapper
class OtherIDInfo:
    construct = Struct(
        'procedure_date' / constructs.TS(Int64ul),
        'lspro_id' / Int32ul,
        'full_name' / constructs.String16
    )

    def time_shift(self, shift_amount):
        """
        Shift the object in time by a give amount
        :param shift_amount: timestamp shift (hundreds of nanoseconds)
        :return:
        """
        self.procedure_date.time_shift(shift_amount)


@wrapper
class Marker:
    construct = constructs.Marker

    def time_shift(self, shift_amount):
        """
        Shift the object in time by a give amount
        :param shift_amount: timestamp shift (hundreds of nanoseconds)
        :return:
        """
        self.time.time_shift(shift_amount)


@wrapper
class IntervalGroup:
    construct = Struct(
        'markers' / PrefixedArray(Int32ul, Marker.C),
        'details' / PrefixedArray(Int32ul, LazyBound(lambda: Detail.C)),
    )

    def time_shift(self, shift_amount):
        """
        Shift the object in time by a give amount
        :param shift_amount: timestamp shift (hundreds of nanoseconds)
        :return:
        """
        for marker in self.markers:
            marker.time_shift(shift_amount)
        for detail in self.details:
            detail.time_shift(shift_amount)

    def walk_details(self, keep_function):
        """
        Walk though all the details, returning those that match the keep function

        :param keepfunction: function called on each element to determine if the element should be returned
        :return:
        """
        return [i for detail in self.details for i in detail.walk_details(keep_function)]


@wrapper
class Detail:
    construct = Struct(
        'class_name' / constructs.String8,
        Const(0, Int32ul),
        'name' / constructs.String16,
        'id' / Int32ul,
        'invisible' / Int8ul,  # Invisible details: CatCode, CatCodeTime, File2, FileName, PCL*, Status, StimID, UID/SUID, __GG__
        'ablation_detail' / Int8ul,  # Ablation details: Ave and Max Current/Impedance/Power/Temperature, FileName and Energy Source
        'pacing_detail' / Int8ul,  # Pacing-related flags
        'unknown_flags' / Int8ul,
        'data' / Switch(this['class_name'],
            {
                'String': constructs.String16,
                'IntervalGroup': IntervalGroup.C,
                'Interval': Struct('Marker 1' / Marker.C, 'Marker 2' / Marker.C, 'Unknown' / PrefixedArray(Int32ul, Int16ul)),
                'GraphicGroup': PrefixedArray(Int32ul, Marker.C),
                'Number': Struct('Value' / Float64l, 'Unknown' / Array(5, Int32ul)),
                'Formula': constructs.String16
            })
        )

    def is_uid(self) -> bool:
        """
        Is the element a UID?
        :return: boolean
        """
        return self.class_name == 'String' and self.name == 'UID'

    def is_suid(self) -> bool:
        return self.class_name == 'String' and self.name == 'SUID'

    def is_abl_filename(self) -> bool:
        return self.class_name == 'String' and self.name == 'FileName'

    def is_fluoro_filename(self) -> bool:
        return self.class_name == 'String' and self.name == 'File2'

    def walk_details(self, keep_function):
        """
        Walk though all the details in the object + it's children, returning those that match the keep function

        :param keep_function: function called on each element to determine if the element should be returned
        :return:
        """
        if keep_function(self):
            to_return = [self]
        else:
            to_return = []
        if self.class_name == 'IntervalGroup':
            to_return += self.data.walk_details(keep_function)
        return to_return

    @staticmethod
    def change_detail(shift_amount: int, in_detail: str, keep_slice: slice, modify_slice: slice, str_format: str,
                      rounding: int = 60*10**6):
        '''
        Change detail according to date shift
        :param shift_amount: time shift (filetime units)
        :param in_detail: detail to modify
        :param keep_slice: slice of filename to keep, before modification
        :param modify_slice: slice of detail string to modify
        :param str_format: format of the date in the modify-slice area
        :param rounding: Rounding in microseconds
        :return: new filename
        '''

        # Extract part of the name to keep
        base_str = in_detail[keep_slice]
        date_str = base_str[modify_slice]
        old_date = datetime.strptime(date_str, str_format)

        # Time shift the date
        new_date = old_date + ft_to_dt_delta(shift_amount)
        if shift_amount < 0:
            new_date += timedelta(microseconds=rounding // 2)

        # Generate new string
        return (base_str[:modify_slice.start] +
                new_date.strftime(str_format)[:len(date_str)] +
                base_str[modify_slice.stop:])

    def time_shift(self, shift_amount):
        """
        Time shift the object by a given amount, modifying timestamps and children objects
        :param shift_amount: timestamp shift (hundreds of nanoseconds)
        :return:
        """
        if self.class_name == 'Interval':
            self.data['Marker 1'].time_shift(shift_amount)
            self.data['Marker 2'].time_shift(shift_amount)
        elif self.class_name == 'IntervalGroup':
            self.data.time_shift(shift_amount)

        if self.is_uid() and self.data:
            self.data = str(int(self.data) + shift_amount)

        if self.is_abl_filename() and self.data:
            self.data = self.change_detail(shift_amount, self.data,  slice(-30, None), slice(-21, -8), '%Y%m%d-%H%M')

        if self.is_fluoro_filename() and self.data:
            self.data = self.change_detail(shift_amount, self.data, slice(None), slice(0, 17), '%Y%m%d%H%M%S%f', 10**3)


@wrapper
class Child:
    construct = Struct(
        'class_name' / constructs.String8,
        Const(0, Int32ul),
        'avi_filename' / If(this.class_name == 'FluoroEvent', constructs.String16),
        'flags' / If(lambda this: this.class_name != 'Procedure' and this.class_name != 'Protocol', BitStruct(
            Padding(6),
            'report' / Flag,
            'waveform' / Flag
        )),
        'fluoro_unknown' / If(this['class_name'] == 'FluoroEvent', Int32ul),
        'medication_unknown' / If(this['class_name'] == 'MedicationEvent', Int32ul),
        'time' / constructs.TS(Int64ul),
        'id' / Int32ul,
        'name' / constructs.String16,
        Const(0, Int32ul),
        'recording' / Int32ul,
        'tab' / Int32sl,
        'scroll_rate' / Int32sl,
        'unknown' / Int32ul,
        'comment' / constructs.String16,
        'details' / PrefixedArray(Int32ul, Detail.C),
        'children' / PrefixedArray(Int32ul, LazyBound(lambda: Child.C)),
        'correlation' / If(lambda this: this['class_name'] == 'MapAnalysisEventTM' or this['class_name'] == 'MapAnalysisEventSub', Struct(
            'unknown' / Int32ul,
            'start_time' / constructs.TS(Int64ul),
            'stop_time' / constructs.TS(Int64ul),
            'unknown2' / Int64ul
        )),
        'map_reference_unknown' / If(lambda this: this['class_name'] == 'MapRefEventTM' or this['class_name'] == 'MapRefEventSub', Int32ul),
        'map_reference_data' / If(lambda this: this['class_name'] == 'MapRefEventTM' or this['class_name'] == 'MapRefEventSub', PrefixedArray(Int32ul, constructs.TMReference)),
    )

    def export_event(self):
        details = {
            'id': self.id,
            'class_name': self.class_name,
            'name': self.name,
            'comment': self.comment,
            'report_flag': self.flags['report'],
            'waveform_flag': self.flags['waveform'],
            'time': self.time.value,
        }
        return details

    def time_shift(self, shift_amount):
        """
        Time shift the object by a given amount, modifying timestamps and children objects
        :param shift_amount: timestamp shift (hundreds of nanoseconds)
        :return:
        """
        self.time.time_shift(shift_amount)
        if self.correlation:
            self.correlation['start_time'].time_shift(shift_amount)
            self.correlation['stop_time'].time_shift(shift_amount)

        if self.map_reference_data:
            for idata in self.map_reference_data:
                idata['timestamp'].time_shift(shift_amount)

        if self.class_name == 'FluoroEvent' and getattr(self, 'avi_filename', None):
            self.avi_filename = Detail.change_detail(shift_amount, self.avi_filename,  slice(None), slice(0, 17), '%Y%m%d%H%M%S%f', 10**3)

        for child in self.children:
            child.time_shift(shift_amount)
        for detail in self.details:
            detail.time_shift(shift_amount)

    def walk(self, keep_function):
        to_return = [i for child in self.children for i in child.walk(keep_function)]
        if keep_function(self):
            to_return += [self]
        return to_return

    def walk_details(self, keep_function):
        to_return = [i for detail in self.details for i in detail.walk_details(keep_function)]
        to_return += [i for child in self.children for i in child.walk_details(keep_function)]
        return to_return


@wrapper
class Annotation:
    construct = constructs.Annotation

    def time_shift(self, shift_amount):
        self.pt1x.time_shift(shift_amount)
        self.pt2x.time_shift(shift_amount)


@wrapper
class EPDBFile:
    construct = Struct(
        'patient_info' / PatientInfo.C,
        'rec_files' / PrefixedArray(Int32ul, RecFile.C),
        'annotations' / PrefixedArray(Int32ul, Annotation.C),
        'unknown_dates' / PrefixedArray(Int32ul, Struct('TS1' / constructs.TS(Int64ul),
                                                        'TS2' / constructs.TS(Int64ul),
                                                        'ID' / Int32ul)),
        'other_info' / OtherIDInfo.C,
        Const(0, Int64sl),
        Const(-1, Int64sl),
        Const(0, Int64sl),
        'details' / PrefixedArray(Int32ul, Detail.C),
        'children' / PrefixedArray(Int32ul, Child.C)
    )
    _recfiles = []
    _ablfiles = []

    @property
    def epdb_foldername(self):
        return self._foldername

    @epdb_foldername.setter
    def epdb_foldername(self, value):
        self._foldername = value

    @property
    def epdb_filename(self):
        return self._filename

    @epdb_filename.setter
    def epdb_filename(self, value):
        self._filename = value

    @property
    def study_uid(self):
        suid = [detail.data for detail in self.details if detail.is_suid()]
        if len(suid) > 1:
            raise ValueError('Found more than a single procedure Study UID')

        if suid:
            return suid[0]
        return None

    @study_uid.setter
    def study_uid(self, value):
        # Clear existing Study UIDs
        self.details = [detail for detail in self.details if not detail.is_suid()]

        # Get next available id
        try:
            next_i = max([i.id for i in self.walk_details(lambda x: True)]) + 1
        except ValueError:
            next_i = 1

        # Create new Detail with SUID
        self.details.append(Detail(id=next_i, class_name='String', name='SUID', invisible=1, data=str(value)))

    @property
    def study_id(self):
        sid = [detail.data for detail in self.details if detail.is_uid()]
        if len(sid) > 1:
            raise ValueError('Found more than a single procedure Study ID')

        if sid:
            return sid[0]
        return None

    @study_id.setter
    def study_id(self, value):
        # Clear existing Study IDs
        self.details = [detail for detail in self.details if not detail.is_uid()]

        # Get next available id
        try:
            next_i = max([i.id for i in self.walk_details(lambda x: True)]) + 1
        except ValueError:
            next_i = 1

        # Create new Detail with SUID
        self.details.append(Detail(id=next_i, class_name='String', name='UID', invisible=1, data=str(value)))

    def walk_details(self, keep_function):
        to_return = [i for child in self.children for i in child.walk_details(keep_function)]
        to_return += [i for detail in self.details for i in detail.walk_details(keep_function)]
        return to_return

    def walk(self, keep_function=None):
        if keep_function is None:
            keep_function = lambda x: True

        to_return = [i for child in self.children for i in child.walk(keep_function)]
        return to_return

    def ablation_stats(self):
        duration = [int(i.data) for i in self.walk_details(lambda x: x.class_name == 'String' and x.name == 'Duration')]
        powers = [int(i.data) for i in self.walk_details(lambda x: x.class_name == 'String' and x.name == 'Ave Power')]
        total_duration = sum(duration)
        average_power = sum([i * j for i, j in zip(duration, powers)]) / total_duration
        return {'total_ablation': total_duration, 'average_power': average_power}

    def procedure_duration(self):
        """ Estimate procedure duration using time between first and last events"""
        import numpy as np
        from sklearn.cluster import DBSCAN
        # List all timestamps
        timestamps = {ts for ts in gc.get_objects() if isinstance(ts, constructs.FTTimestamp)}
        
        # Remove those that do not correspond to procedure events
        timestamps.remove(self.patient_info.date_of_birth)
        timestamps.remove(self.patient_info.study_date_time)
        timestamps.remove(self.other_info.procedure_date)
        for ud in self.unknown_dates:
            timestamps.remove(ud.TS1)
            timestamps.remove(ud.TS2)
        
        # Get timestamp values in seconds and put into numpy array
        timestamps = np.asarray([ts.value / 10**7 for ts in timestamps]).reshape(-1, 1)

        # Perform clustering to exlude potential residual outliers
        model = DBSCAN(eps=3600, min_samples=3)
        labels = model.fit_predict(timestamps)
        unique_labels, label_counts = np.unique(labels, return_counts=True)
        best_cluster = unique_labels[label_counts.argmax()]
        timestamps = timestamps[labels == best_cluster]

        # Compute time delta
        delta = timestamps.max() - timestamps.min()
        return delta

    def export_events(self):
        events = [i.export_event() for i in self.walk()]
        for event in events:
            event['time_offset'] = event['time'] - self.other_info.procedure_date.value
            event['study_id'] = self.study_id
        return events

    def time_shift(self, shift_amount):
        """
        Apply a given time shift to the entire procedure data

        :param shift_amount: shift to apply in file_time units
        :param dest_dir: destination directory for the modified .rec files
        :return:
        """

        for annotation in self.annotations:
            annotation.time_shift(shift_amount)
        for date in self.unknown_dates:
            date['TS1'].time_shift(shift_amount)
            date['TS2'].time_shift(shift_amount)
        self.other_info.time_shift(shift_amount)
        for child in self.children:
            child.time_shift(shift_amount)
        for rec_file in self.rec_files:
            rec_file.time_shift(shift_amount)
 
    def compute_shift_amount(self, new_procedure_date=datetime(2000, 1, 1)):
        return dt_to_ft(new_procedure_date) - self.other_info.procedure_date.value

    def update_details(self):
        """
        Regenerate folder name from the patient data and store in the folder name attribute
        Regenerate full name and store in other info
        :return: final folder name and fullname
        """
        if self.other_info.procedure_date:
            study_date = ft_to_dt(self.other_info.procedure_date.value).strftime('%b-%d-%Y')
        else:
            study_date = ''

        if self.patient_info.study_name:
            study_str = '{' + self.study_name + '} '
        else:
            study_str = ''

        fullname = self.patient_info.full_name()
        folder_name = f'{fullname} [{self.patient_info.nip}] {study_str}{study_date}'

        self.patient_info.folder_name = folder_name
        self.other_info.full_name = fullname

        return folder_name, fullname

    def anonymous_copy(self, new_procedure_date=datetime(2000, 1, 1)):
        """
        Create an anonymous copy of the epdb data
        """
        anonymized = deepcopy(self)
        anonymized.patient_info = PatientInfo.anonymous()

        # Reset other potential identifying info
        anonymized.other_info.full_name = anonymized.patient_info.full_name()
        anonymized.other_info.lspro_id = 0
        anonymized.details = []

        # Time shift
        anonymized.time_shift(self.compute_shift_amount(new_procedure_date))

        # Modify properties
        anonymized.epdb_filename = ''
        anonymized.epdb_foldername = ''

        return anonymized
    