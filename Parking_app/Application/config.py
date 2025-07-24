import os
from dotenv import load_dotenv,find_dotenv
load_dotenv(find_dotenv())

class Config():
    SECRET_KEY=os.environ.get('SECRET_KEY')
    SQLALCHEMY_DATABASE_URI=os.environ.get('SQLALCHEMY_DATABASE_URI')
    SECURITY_LOGIN_URL=os.environ.get('SECURITY_LOGIN_URL')
    SECURITY_REGISTERABLE=os.environ.get('SECURITY_REGISTERABLE')
    SECURITY_LOGINABLE=os.environ.get('SECURITY_LOGINABLE')

    SECURITY_MSG_UNAUTHENTICATED=('PLease Login to Continue','error')
    SECURITY_MSG_UNAUTHORIZED=('Permission Denied','error')

    MAIL_SERVER   = os.environ.get('Mail_Server')
    MAIL_PORT     = os.environ.get('Mail_Port')
    MAIL_USE_TLS  = os.environ.get('Mail_Use_TLS')
    MAIL_USERNAME = os.environ.get('Mail_Username')
    MAIL_PASSWORD = os.environ.get('Mail_Password')
    
   
