import logging
def setupLOGGER():
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', datefmt='%H:%M:%S')
    return logging.getLogger('vk_bot')
logger = setupLOGGER()
