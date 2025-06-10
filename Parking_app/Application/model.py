from flask_sqlalchemy import SQLAlchemy
from datetime import datetime,timezone

db=SQLAlchemy()

#create al basic table for the web

class User(db.Model):
    __tablename__='user'
    id=db.Column(db.Integer,primary_key=True,autoincrement=True)
    name=db.Column(db.String,unique=False,nullable=False)
    email=db.Column(db.String,unique=True,nullable=False)
    password=db.Column(db.String,unique=False,nullable=False)
    created_at=db.Column(db.DateTime,default=lambda:datetime.now(timezone.utc),unique=False,nullable=False)
    is_active=db.Column(db.Boolean,default=True,unique=False,nullable=False)
    last_seen=db.Column(db.DateTime,default=lambda:datetime.now(timezone.utc),unique=False,nullable=False)
    role=db.Column(db.String,default='user',unique=False,nullable=False)
    spot=db.relationship('Reserved_spot',back_populates='user',cascade='all,delete-orphan',lazy='dynamic')
    data=db.relationship('Spot_data',back_populates='user')
class Parking_lot(db.Model):
    __tablename__='parking_lot'
    id=db.Column(db.Integer,primary_key=True,autoincrement=True)
    max_spot=db.Column(db.Integer,unique=False,nullable=False)
    created_at=db.Column(db.DateTime,default=datetime.now(timezone.utc),unique=False,nullable=False)
    address=db.Column(db.String,unique=False,nullable=False)
    pin_code=db.Column(db.String,unique=False,nullable=False)
    
    spots=db.relationship('Parking_spot',back_populates='lot',cascade='all,delete-orphan',lazy='dynamic')

class Parking_spot(db.Model):
    __tablename__='parking_spot'
    id=db.Column(db.Integer,primary_key=True,autoincrement=True)
    price_per_hour=db.Column(db.Integer,unique=False,nullable=False)
    is_reserved=db.Column(db.Boolean,default=False,unique=False,nullable=False)
    created_at=db.Column(db.DateTime,default=lambda:datetime.now(timezone.utc),unique=False,nullable=False)
    lot_id=db.Column(db.Integer,db.ForeignKey('parking_lot.id'),unique=False,nullable=False)
    reserved=db.relationship('Reserved_spot',back_populates='spot',cascade='all,delete-orphan',lazy='dynamic')
    lot=db.relationship('Parking_lot',back_populates='spots')

class Reserved_spot(db.Model):
    __tablename__='reserved_spot'
    id=db.Column(db.Integer,primary_key=True,autoincrement=True)
    price_per_hour=db.Column(db.Integer,unique=False,nullable=False)
    #no_plate=db.Column(db.String,unique=True,nullable=True)
    parked=db.Column(db.Boolean,default=True,unique=False,nullable=False)
    spot_id=db.Column(db.Integer,db.ForeignKey('parking_spot.id'),unique=False,nullable=False)
    user_id=db.Column(db.Integer,db.ForeignKey('user.id'),unique=False,nullable=False)
    
    user=db.relationship('User',back_populates='spot')

    spot=db.relationship('Parking_spot',back_populates='reserved')
    data=db.relationship('Spot_data',back_populates='spot',lazy='dynamic')

#finding some way to manage the timstamp history  
class Spot_data(db.Model):
    __tablename__='Spot_data'
    id=db.Column(db.Integer,primary_key=True,autoincrement=True)
    #price_till_now=db.Column(db.Integer,unique=False,nullable=False)
    starting_timestamp=db.Column(db.DateTime,default=lambda:datetime.now(timezone.utc),unique=False,nullable=False)
    ending_timestamp=db.Column(db.DateTime,unique=False,nullable=True)
    rspot_id=db.Column(db.Integer,db.ForeignKey('reserved_spot.id'),unique=False,nullable=False)
    spot_id=db.Column(db.Integer,unique=False,nullable=False)
    user_id=db.Column(db.Integer,db.ForeignKey('user.id'))
    user=db.relationship('User',back_populates='data')
    spot=db.relationship('Reserved_spot',back_populates='data')








