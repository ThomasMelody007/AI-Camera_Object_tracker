"""AI Camera Object Tracker entry point."""
import sys
import os
import logging
import faulthandler
from pathlib import Path
from multiprocessing import freeze_support

def main():
    freeze_support()
    home=Path.home()/'.ai_camera_tracker'
    home.mkdir(parents=True,exist_ok=True)
    from logging.handlers import RotatingFileHandler
    handler=RotatingFileHandler(home/'application.log',maxBytes=2_000_000,backupCount=2,encoding='utf8')
    logging.basicConfig(level=logging.INFO,handlers=[handler],format='%(asctime)s %(levelname)s %(message)s')
    if getattr(sys,'frozen',False):
        os.chdir(home)
    with open(home/'crash.log','a',encoding='utf8') as crash:
        faulthandler.enable(file=crash)
        try:
            logging.info('AI Camera Object Tracker 1.0.0.1 starting')
            if '--model-test' in sys.argv:
                logging.info('Model test: importing dependencies')
                import numpy as np
                from detector import Detector
                from face_analysis import FaceAnalysis
                frame=np.zeros((320,320,3),dtype=np.uint8)
                import torch, torchvision
                logging.info('Torch %s / torchvision %s',torch.__version__,torchvision.__version__)
                assert torchvision.ops.nms(torch.tensor([[0.,0.,10.,10.],[1.,1.,9.,9.]]),torch.tensor([.9,.8]),.5).tolist()==[0]
                logging.info('Model test: native NMS passed; loading YOLO')
                Detector().track(frame,.35,320)
                logging.info('Model test: YOLO passed; loading YuNet')
                FaceAnalysis().detect(frame,.75)
                logging.info('Packaged model inference checks passed')
                return 0
            from interface import launch
            return launch()
        except Exception:
            logging.exception('Startup failed')
            if '--model-test' in sys.argv or '--smoke-test' in sys.argv:
                return 1
            try:
                from PySide6.QtWidgets import QApplication,QMessageBox
                app=QApplication.instance() or QApplication([])
                QMessageBox.critical(None,'AI Camera Object Tracker','Startup failed. See '+str(home/'application.log'))
            except Exception:
                pass
            return 1
        finally:
            faulthandler.disable()

if __name__=='__main__':
    raise SystemExit(main())
