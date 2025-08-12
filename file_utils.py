import os

def get_mandatory_files(root: str):
    """ List mandatory files in a source LSPRO case folder """
    # Rec files
    filenames = {os.path.join(root, f): '' for f in os.listdir(root) if f.endswith('.rec')}

    # Ablation files
    ablation_folder = os.path.join(root, 'Ablation')
    filenames.update({os.path.join(root, 'Ablation', f): 'Ablation' for f in os.listdir(ablation_folder) if f.endswith('.abl')})
    
    # NextAblId file
    if 'NextAblId' in os.listdir(ablation_folder):
        filenames[os.path.join(root, 'Ablation', 'NextAblId')] = 'Ablation'
    
    # FluoroData files
    fluorodata_folder = os.path.join(root, 'FluoroData')
    filenames.update({os.path.join(root, 'FluoroData', f): 'FluoroData' for f in os.listdir(fluorodata_folder) if f.endswith('.avi')})
    
    return filenames

def make_folders(root: str):
    """ Make the folders for the LSPRO case """
    folders = ['Ablation', 'FluoroData', 'Logs', 'PatientBackUp', 'PLogTransactions', 'RecoveryInfo', 'ReportData', 'Undo']
    folders = [os.path.join(root, f) for f in folders]
    
    for f in folders:
        os.makedirs(f)
    

