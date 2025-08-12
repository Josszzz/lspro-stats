import os
import json
from datetime import datetime

def make_info_file(path, from_archive=True):
    """
    Create an explorer.json file with info concerning the creation of the study

    :param path: path to create the file
    :param from_archive: flag to indicate if the data in folder comes from an archive or a blank file
    :return:
    """

    filename = os.path.join(path, ARCHIVE_INFO_FILENAME)
    data = {
        'from_dicom': True,
        'creation_date_time': datetime.now().strftime('%Y-%m-*d %H:%M:%S'),
    }
    if from_archive:
        data['archived'] = True
        data['comment'] = 'LS PRO case regenerated from dicom archive using the LS PRO connector tool'
    else:
        data['archived'] = False
        data['comment'] = 'LS PRO case generated from dicom worklist using the LS PRO connector tool'

    with open(filename, 'w') as f:
        json.dump(data, f)


def read_info_file(path):
    """
    Read potential information file and output the results

    :param path: path to the folder containing the information file
    :return:
    """
    filename = os.path.join(path, ARCHIVE_INFO_FILENAME)
    data = {
        'archived': False,
        'from_dicom': False,
        'comment': 'Info file not found',
        'creation_date_time': None
    }
    try:
        with open(filename) as f:
            data.update(json.load(f))
    except (FileNotFoundError, json.JSONDecodeError, TypeError):
        pass

    return data


def archive_info_file(path):
    """
    Modify info file and set the archive parameter to True
    :param path: containing folder
    :return:
    """
    data = read_info_file(path)
    data.update({'archived': True})

    filename = os.path.join(path, ARCHIVE_INFO_FILENAME)
    with open(filename, 'w') as f:
        json.dump(data, f)

