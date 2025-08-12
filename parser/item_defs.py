from parser.filetime import ft_to_dt


class PatientListItem(object):
    def __init__(self, patient_data=None, parent=None):
        self.parentItem = parent
        self.childItems = []
        self._model = None
        if patient_data:
            self._dob = ft_to_dt(patient_data['date_of_birth']) if patient_data['date_of_birth'] else None
            dob_label = self._dob.strftime('%Y-%m-%d') if self._dob else ''
            self._study_date = ft_to_dt(patient_data['study_date']) if patient_data['study_date'] else None
            study_date_label = self._study_date.strftime('%Y-%m-%d') if self._study_date else ''
            self._folder = patient_data['folder_name']
            flags = [patient_data['from_dicom'], patient_data['archived'], patient_data['has_rec']]
            flags_str = ['◼' if f else ' ' for f in flags]

            self.itemData = [patient_data['name'], patient_data['middle_initial'], patient_data['first_name'],
                             dob_label, study_date_label, patient_data['study_name']] + flags_str

        else:   # Default values to initialize the first line of the list
            self._dob = None
            self._study_date = None
            self.itemData = ['Last Name', 'MI', 'First Name', 'Date of Birth', 'Study Date', 'Study Description',
                             'P', 'A', 'D']
            self._folder = None

    def appendChild(self, item):
        self.childItems.append(item)

    def child(self, row):
        return self.childItems[row]

    def childCount(self):
        return len(self.childItems)

    def columnCount(self):
        return len(self.itemData)

    def data(self, column):
        try:
            return self.itemData[column]
        except IndexError:
            return None

    def parent(self):
        return self.parentItem

    def row(self):
        if self.parentItem:
            return self.parentItem.childItems.index(self)
        return 0

    def date_of_birth(self):
        return None

    def folder(self):
        return self._folder

    def study_date(self):
        return self._study_date

    def full_name(self):
        return self.itemData[0] + ', ' + self.itemData[2]


class WorkListItem(object):
    def __init__(self, patient_data=None, parent=None):
        self.parentItem = parent
        self.childItems = []
        self._model = None
        if patient_data:
            self._dob = patient_data['date_of_birth']
            dob_label = self._dob.strftime('%Y-%m-%d') if self._dob else ''
            self._dicom_data = patient_data['dicom_dataset']
            self.itemData = [patient_data['name'], patient_data['middle_initial'], patient_data['first_name'],
                             dob_label, patient_data['study_name']]

        else:   # Default values to initialize the first line of the list
            self._dob = None
            self._dicom_data = None
            self.itemData = ['Last Name', 'MI', 'First Name', 'Date of Birth', 'Study Description']

    def appendChild(self, item):
        self._model.layoutAboutToBeChanged.emit()
        self.childItems.append(item)
        item._model = self._model
        self._model.layoutChanged.emit()

    def child(self, row):
        return self.childItems[row]

    def childCount(self):
        return len(self.childItems)

    def columnCount(self):
        return len(self.itemData)

    def data(self, column):
        try:
            return self.itemData[column]
        except IndexError:
            return None

    def parent(self):
        return self.parentItem

    def row(self):
        if self.parentItem:
            return self.parentItem.childItems.index(self)
        return 0

    def dicom_data(self):
        return self._dicom_data

    def study_date(self):
        return None


class RestoreListItem(object):
    def __init__(self, patient_data=None, parent=None):
        self.parentItem = parent
        self.childItems = []
        self._model = None
        if patient_data:
            self._dob = patient_data['date_of_birth']
            dob_label = self._dob.strftime('%Y-%m-%d') if self._dob else ''
            self._study_date = patient_data['study_date']
            study_date_label = self._study_date.strftime('%Y-%m-%d') if self._study_date else ''
            self._study_uid = patient_data['study_uid']

            self.itemData = [patient_data['name'], patient_data['middle_initial'], patient_data['first_name'],
                             dob_label, study_date_label, patient_data['study_name']]

        else:   # Default values to initialize the first line of the list
            self._dob = None
            self._study_date = None
            self.itemData = ['Last Name', 'MI', 'First Name', 'Date of Birth', 'Study Date', 'Study Description']
            self._study_uid = None

    def appendChild(self, item):
        self._model.layoutAboutToBeChanged.emit()
        self.childItems.append(item)
        item._model = self._model
        self._model.layoutChanged.emit()

    def child(self, row):
        return self.childItems[row]

    def childCount(self):
        return len(self.childItems)

    def columnCount(self):
        return len(self.itemData)

    def data(self, column):
        try:
            return self.itemData[column]
        except IndexError:
            return None

    def parent(self):
        return self.parentItem

    def row(self):
        if self.parentItem:
            return self.parentItem.childItems.index(self)
        return 0

    def study_date(self):
        return self._study_date

    def study_uid(self):
        return  self._study_uid

    def full_name(self):
        return self.itemData[0] + ', ' + self.itemData[2]
