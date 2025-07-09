from flask_sqlalchemy import SQLAlchemy
from datetime import datetime,timezone
from flask_security import UserMixin,RoleMixin
db=SQLAlchemy()

#create al basic table for the web
roles_users = db.Table('roles_users',
    db.Column('user_id', db.Integer, db.ForeignKey('user.id')),
    db.Column('role_id', db.Integer, db.ForeignKey('role.id')))

class Role(db.Model, RoleMixin):
  id = db.Column(db.Integer, primary_key=True,autoincrement=True)
  name = db.Column(db.String, unique=True)
  description = db.Column(db.String)
  users=db.relationship('User',secondary=roles_users,back_populates='roles')
class User(db.Model,UserMixin):
    __tablename__='user'
    id=db.Column(db.Integer,primary_key=True,autoincrement=True)
    user_name=db.Column(db.String,unique=True,nullable=False)
    name=db.Column(db.String,unique=False,nullable=False)
    email=db.Column(db.String,unique=True,nullable=False)
    password=db.Column(db.String,unique=False,nullable=False)
    address=db.Column(db.String,unique=False,nullable=False)
    pincode=db.Column(db.String,unique=False,nullable=False)
    contact=db.Column(db.String,unique=True,nullable=False)
    created_at=db.Column(db.DateTime,default=lambda:datetime.now(),unique=False,nullable=False)
    active=db.Column(db.Boolean,default=True,unique=False,nullable=False)
    is_online=db.Column(db.Boolean,default=True,unique=False,nullable=False)
    
    last_seen=db.Column(db.DateTime,default=lambda:datetime.now(),unique=False,nullable=False)
    fs_uniquifier = db.Column(db.String, unique=True, nullable=False)
    
    roles=db.relationship('Role',secondary=roles_users,back_populates='users')
    spot=db.relationship('Reserved_spot',back_populates='user',cascade='all,delete-orphan',lazy='dynamic')
    data=db.relationship('Spot_data',back_populates='user',lazy='dynamic')

    def give_data(self):
        return {
           'Name':self.name,
           'Email':self.email,
           'Contact Details':self.contact,
           'Registered Data':str(self.created_at)[:10],
           'Registered Time':str(self.created_at)[11:16],
           #'Current No of Spot': len(self.spot),


        }





class Parking_lot(db.Model):
    __tablename__='parking_lot'
    id=db.Column(db.Integer,primary_key=True,autoincrement=True)
    location=db.Column(db.String,unique=False,nullable=False)
    max_spot=db.Column(db.Integer,unique=False,nullable=False)
    avg_price=db.Column(db.Integer,unique=False,nullable=False)
    created_at=db.Column(db.DateTime,default=datetime.now(),unique=False,nullable=False)
    address=db.Column(db.String,unique=False,nullable=False)
    pin_code=db.Column(db.String,unique=False,nullable=False)
    
    spots=db.relationship('Parking_spot',back_populates='lot',cascade='all,delete-orphan',lazy='dynamic')
    def give_data(self):
        return {
                'Lot ID':self.id,
                'Lot Loctaion':self.location,
                'Lot Address':self.address,
                'Lot Pincode':self.pin_code,
                'Created on':self.created_at.strftime('%Y-%m-%d'),
                'Created At':self.created_at.strftime('%H:%M'),
                'Lot Average Price':self.avg_price,
                'Lot Maximum Spot':self.max_spot,
                
            }

class Parking_spot(db.Model):
    __tablename__='parking_spot'
    id=db.Column(db.Integer,primary_key=True,autoincrement=True)
    price_per_hour=db.Column(db.Integer,unique=False,nullable=False)
    is_reserved=db.Column(db.Boolean,default=False,unique=False,nullable=False)
    is_booked=db.Column(db.Boolean,default=False,unique=False,nullable=False)
    created_at=db.Column(db.DateTime,default=lambda:datetime.now(),unique=False,nullable=False)
    lot_id=db.Column(db.Integer,db.ForeignKey('parking_lot.id'),unique=False,nullable=False)
    reserved=db.relationship('Reserved_spot',back_populates='spot',cascade='all,delete-orphan',lazy='dynamic')
    lot=db.relationship('Parking_lot',back_populates='spots')

class Reserved_spot(db.Model):
    __tablename__='reserved_spot'
    id=db.Column(db.Integer,primary_key=True,autoincrement=True)
    price_per_hour=db.Column(db.Integer,unique=False,nullable=False)
    starting_timestamp=db.Column(db.DateTime,default=lambda:datetime.now(),unique=False,nullable=False)
    ending_timestamp=db.Column(db.DateTime,unique=False,nullable=True)
    vehicle_no_plate=db.Column(db.String,unique=True,nullable=True)
    vehicle_company=db.Column(db.String,unique=False,nullable=True)
    parked=db.Column(db.Boolean,default=False,unique=False,nullable=False)
    is_released=db.Column(db.Boolean,default=False,unique=False,nullable=False)
    total_price=db.Column(db.Integer,unique=False,nullable=True)
    spot_id=db.Column(db.Integer,db.ForeignKey('parking_spot.id'),unique=False,nullable=False)
    user_id=db.Column(db.Integer,db.ForeignKey('user.id'),unique=False,nullable=False)
    
    user=db.relationship('User',back_populates='spot')

    spot=db.relationship('Parking_spot',back_populates='reserved')
    data=db.relationship('Spot_data',back_populates='spot',lazy='dynamic')
    def give_data(self):
        user=self.user
        return {
                'Reserved_spot_id':self.id,
                'Spot_id':self.spot_id,
                'User_id':self.user_id,
                'Name':user.name,
                'Email':user.email,
                'Contact':user.contact,
                'Registered Data':str(user.created_at)[:10],
                'Registered Time':str(user.created_at)[11:16],
                'Alloted_Data':str(self.starting_timestamp)[:10],
                'Alloted Time':str(self.starting_timestamp)[11:16],
                'Release Data':str(self.ending_timestamp)[:10],

                'Release Time':str(self.ending_timestamp)[10:16],
                'price':self.total_price
            }
        
#finding some way to manage the timstamp history  
class Spot_data(db.Model):
    __tablename__='Spot_data'
    id=db.Column(db.Integer,primary_key=True,autoincrement=True)
    price_till_now=db.Column(db.Integer,unique=False,nullable=True)
    starting_timestamp=db.Column(db.DateTime,default=lambda:datetime.now(),unique=False,nullable=False)
    ending_timestamp=db.Column(db.DateTime,unique=False,nullable=True)
    vehicle_no_plate=db.Column(db.String,unique=False,nullable=True)
    vehicle_company=db.Column(db.String,unique=False,nullable=True)
    rspot_id=db.Column(db.Integer,db.ForeignKey('reserved_spot.id'),unique=False,nullable=True)
    spot_id=db.Column(db.Integer,unique=False,nullable=False)
    user_id=db.Column(db.Integer,db.ForeignKey('user.id'))
    user=db.relationship('User',back_populates='data')
    spot=db.relationship('Reserved_spot',back_populates='data')








