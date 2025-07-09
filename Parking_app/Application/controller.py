from flask import request,render_template,redirect,url_for,flash,Blueprint,Response,jsonify,send_file,current_app
from werkzeug.security import generate_password_hash,check_password_hash
from Application.model import db,User,Role,Parking_lot,Parking_spot,Reserved_spot,Spot_data
from flask_security import login_required,current_user,auth_required
from flask_security.utils import login_user,logout_user
from flask_restful import Api,Resource
import random
import pandas as pd
from datetime import datetime,timezone
from io import BytesIO

auth=Blueprint('auth',__name__)
main=Blueprint('main',__name__)

auth_api=Api(auth)
main_api=Api(main)



def get_data():
    data={}
    if request.is_json:
        data.update(request.json)
    else:
        data.update(request.args.to_dict())
        data.update(request.form.to_dict())
        
    return data

def check(data:dict,fields:list ):
    for key in data :
        if key not in fields:
            return f"Please Enter {key}"
        else:
            if key =='email':
                if data[key][-10:]!='@gmail.com':
                    return f"Invalid Email"
            if not data[key].strip() :
                return f"The Enter {key}  is Invalid"



#first set_up Authentication routes
@auth.route('/login',methods=['POST','GET'])
def login():
    if request.method=='POST':
        data=get_data()
        fields=['User Name','Password']
        message=check(data,fields)
        if message:
            flash(f"{message}",'error')
            return redirect(url_for('auth.login'))
        user=User.query.filter_by(user_name=data['User Name']).first()
        if user:
            
            if check_password_hash(user.password,data['Password']):
                if  not user.active:
                    flash('Sorry But You Are Blocked By The Admin','error')
                    
                    return redirect(url_for('auth.login'))
                elif user.roles==['admin']:
                    login_user(user)
                    #return to admin dashboard
                    return redirect(url_for('main.admin'))
                #return to user dashboard
                else:
                    user.is_online=True
                    db.session.commit()
                 
                    login_user(user)
                
                    return redirect(url_for('main.user_dashboard',user_id=user.id))
            #wrong password
            flash('Wrong password','error')
            return redirect(url_for('auth.login'))
        #user don't exist
        flash("User don't exist",'error')
        return redirect(url_for('auth.register'))
    return render_template('login.html')






class Register(Resource):
    
    def get(self):
        return Response(render_template('register.html'),mimetype='text/html')
    def post(self):
        data=get_data()
        fields=['User Name','Name','Email','Password','Address','Pincode','Contact']
        message=check(data,fields)
        if message:
            flash(f"{message}",'error')
            return redirect(url_for('auth.register'))
        user_datastore=current_app.user_datastore
    

        #check if user already exist
        user1=user_datastore.find_user(user_name=data['Email'])
        if user1:
            flash('Already Have Account','error')
            if request.is_json:
                return jsonify({"message":'User  Already Exist'})
            return redirect(url_for('auth.login'))
        #check if is User Name is Already Taken or not
        user2=user_datastore.find_user(user_name=data['User Name'])
     

        if user2:
            name=''
            for i in range(1,4):
                name=data['user_name']+str(random.randint(1,999))
                if not user_datastore.find_user(user_name=name):
                   flash(f"User Name:{data['User Name']} is Already Taken Try,{name}",'error')
                   return redirect(url_for('auth.register'))
            
            if request.is_json:
                return jsonify({"message":'This User Name Is Already Taken'})
            
        
        hash_password=generate_password_hash(data['Password'],salt_length=16)
        user=user_datastore.create_user(user_name=data['User Name'],name=data['Name'],email=data['Email'],password=hash_password,contact=data['Contact'],address=data['Address'],pincode=data['Pincode'])
        user_role=user_datastore.find_role('user')
        user_datastore.add_role_to_user(user,user_role)
   
        db.session.commit()
        if request.is_json:
            return jsonify({"message":'User is created'})
        flash('user successfully created','success')
        return redirect(url_for('auth.login'))

@main.route('/')
def home():
    return render_template('home.html')   



@auth_required('session')
@main.route('/admin',methods=['POST','GET'])
def admin():
    if  not current_user.has_role('admin'):
        flash('Access Denied','error')
        return  redirect(url_for('auth.login'))
    user_datastore=current_app.user_datastore
    if request.method=='POST':
        data=get_data()
        #for bloacking and un blocking users
        user=user_datastore.find_user(id=data['user_id'])
        if user.active:
            user.active=False
        else:
            user.active=True   
        db.session.commit()
        return redirect(url_for('main.admin'))
 
    user_role=user_datastore.find_role('user')
    users=user_role.users
    Total_users=len(user_role.users)
    Total_lots=len(Parking_lot.query.all())
    Total_spots=len(Parking_spot.query.all())
    Total_reserved_spot=len(Reserved_spot.query.all())
        
    return render_template('admin_dashboard.html',users=users,Total_users=Total_users,Total_lots=Total_lots,Total_spots=Total_spots,Total_reserved_spot=Total_reserved_spot)


@auth_required('session')
@main.route('/admin_lot')
def admin_lot():
    if  not current_user.has_role('admin'):
        flash('Access Denied','error')
        return  redirect(url_for('auth.login'))
    user_datastore=current_app.user_datastore
    user_role=user_datastore.find_role('user')
    users=user_role.users
    Total_users=len(user_role.users)
    Total_lots=len(Parking_lot.query.all())
    Total_spots=len(Parking_spot.query.all())
    Total_reserved_spot=len(Reserved_spot.query.all())
    lots=Parking_lot.query.all()
    return render_template('admin_lot.html',lots=lots,users=users,Total_users=Total_users,Total_lots=Total_lots,Total_spots=Total_spots,Total_reserved_spot=Total_reserved_spot)
    
@auth_required('session')
@main.route('/admin_spot')
def admin_spot():
    if  not current_user.has_role('admin'):
        flash('Access Denied','error')
        return  redirect(url_for('auth.login'))
    lots=Parking_lot.query.all()
    return render_template('admin_spot.html',lots=lots)
    

class Book(Resource):
    @auth_required('session')
    def post(self):
        #firstly check the current user
        if  not current_user.has_role('admin'):
            flash('Access Denied','error')
            return  redirect(url_for('auth.login'))
        

        data=get_data()
        spot=Parking_spot.query.filter_by(id=data['spot_id']).first()
        
        if spot.is_booked:
            spot.is_booked=False
            flash('Spot is Released','success')
            if request.is_json:
                return jsonify({'message':'Spot is Released'})
        else:
            spot.is_booked=True
            flash('Spot is Alloted','success')
            if request.is_json:
                return jsonify({'message':'Spot is Alloted'})
        db.session.commit()
        return redirect(url_for('main.admin_spot'))


class Book_Spot(Resource):
    @auth_required('session')
    def post(self):
        Data=get_data()
       #check if the user is not change url parameters
        if str(current_user.id) != Data['user_id']:
            flash('Permission Denied','error')
            return redirect(url_for('auth.login'))
        
        Data['user_id']=int(Data['user_id'])
        Data['lot_id']=int(Data['lot_id'])
        lot=Parking_lot.query.filter_by(id=Data['lot_id']).first()
        spots=lot.spots.all()
        
        #loop thorought available spot to get a free spot
        for avspot in spots:
            #if the available spot is not reserved or booked
            if not avspot.is_reserved and not avspot.is_booked:
                spot=avspot
                
                reserved_spot=Reserved_spot(price_per_hour=spot.price_per_hour,spot_id=spot.id,user_id=Data['user_id'])
                db.session.add(reserved_spot)
                db.session.flush()
                spot_data=Spot_data(rspot_id=reserved_spot.id,spot_id=spot.id,user_id=Data['user_id'])
                spot.is_reserved=True
                db.session.add(reserved_spot)
                db.session.add(spot_data)
                db.session.commit()
                
                if request.is_json:
                    return jsonify({'message':'Spot is Booked'})
                
                flash('Spot is Booked','success')
                return redirect(url_for('main.user_dashboard',user_id=Data['user_id']))

        flash('All Spots Are Occupied','error')
        return redirect(url_for('main.user_dashboard',user_id=Data['user_id']))
            


#extra functionality classes  


class Search(Resource):
    @auth_required('session')
    def get(self):
        if not current_user.has_role('admin'):
            flash('Permission Denied','error')

        data=get_data()
        
        users=User.query.filter_by(name=data['key']).all()
        lots=Parking_lot.query.filter_by(location=data['key']).all()
        spot=Parking_spot.query.filter_by(id=data['key']).first()

    

        return Response(render_template('search.html',users=users,lots=lots,spot=spot))
    @auth_required('session')
    def post(self):
        if not current_user.has_role('admin'):
            flash('Permission Denied','error')
            return redirect(url_for('auth.login'))
        
        data=get_data()
        key=data['search']
        return redirect(url_for('main.search',key=key))
    
class Download_User(Resource):
    @auth_required('session')
    def get(self):
        data=[]
        users=User.query.filter(User.roles.any(Role.name=='user')).all()
        for user in users:
            details=user.give_data()
            data.append(details)
        
        print(data)

class Download_Lot(Resource):
    @auth_required('session')
    def get(self):
        data=[]
        lots=Parking_lot.query.all()
        for lot in lots:
            details=lot.give_data()
            data.append(details)
        
        print(data)
class Download_Spot(Resource):
    @auth_required('session')
    def get(self):
        data=[]
        reserved_spots=Reserved_spot.query.all()
        for reserved_spot in reserved_spots:
            details=reserved_spot.give_data()
            data.append(details)
        print(data)
        

# lot classes  

@auth_required('session')
@main.route('/lot')
def lot():
    data=get_data()
    lot=Parking_lot.query.filter_by(id=data['lot_id']).first()
    return render_template('lot.html',lot=lot)


class Edit_Lot(Resource):
    @auth_required('session')
    def get(self):
        if not current_user.has_role('admin'):
            flash('Permission Denied','error')
            return redirect(url_for('auth.login'))
        
        data=get_data()
        lot=Parking_lot.query.filter_by(id=data['lot_id']).first()
        return Response(render_template('edit_lot.html',lot=lot),mimetype='text/html')
    @auth_required('session')
    def post(self):
        if not current_user.has_role('admin'):
            flash('Permission Denied','error')
            return redirect(url_for('auth.login'))
        
        Data=get_data()
        fields=['Lot ID','Lot Location','Address','Pincode','Spot','Price']
        message=check(Data,fields)
        if message:
            flash(f"{message}",'error')
            return redirect('/admin')
        

        Data['Lot ID']=int(Data['Lot ID'])
        Data['Spot']=int(Data['Spot'])
        Data['Price']=int(Data['Price'])
        
        lot=Parking_lot.query.filter_by(id=Data['Lot ID']).first()
        for i in range(Data['Spot']):
            new_spot=Parking_spot(price_per_hour=Data['Price'],lot_id=Data['Lot ID'])
            db.session.add(new_spot)
        count=0
        total_price=0
        for spot in lot.spots:
            count+=1
            total_price+=int(spot.price_per_hour)
        lot.avg_price=total_price//count
        lot.max_spot+=Data['Spot']
        db.session.commit()
        if request.is_json:
            return {'message':'spot successfully created'}
        return redirect(url_for('main.lot',lot_id=lot.id))



class Add_Lot(Resource):
    @auth_required('session')
    def get(self):
        if not current_user.has_role('admin'):
            flash('Permission Denied','error')
            return redirect(url_for('auth.login'))
        return Response(render_template('add_lot.html'),mimetype='text/html')
    @auth_required('session')
    def post(self):
        if not current_user.has_role('admin'):
            flash('Permission Denied','error')
            return redirect(url_for('auth.login'))

        Data=get_data()
        fields=['Pincode','Price','Spot','Location','Address']
        message=check(Data,fields)
        if message:
            flash(f"{message}",'error')
            return redirect('/admin')
        Data['Pincode']=int(Data['Pincode'])
        Data['Price']=int(Data['Price'])
        Data['Spot']=int(Data['Spot'])
        #check if user input is none
        
       

        new_lot=Parking_lot(location=Data['Location'],address=Data['Address'],pin_code=Data['Pincode'],avg_price=Data['Price'],max_spot=Data['Spot'])
        db.session.add(new_lot)
        db.session.flush()
        
        #now created spot as per the max spot
        for i in range(Data['Spot']):
            new_spot=Parking_spot(price_per_hour=Data['Price'],lot_id=new_lot.id)
            db.session.add(new_spot)
        db.session.commit()
        flash('Lot is Created','success')
        if request.is_json:
            return jsonify({'message':'Lot is Successfully created'})
        return redirect(url_for('main.admin_lot'))

       

class Delete_Lot(Resource):
    @auth_required('session')
    def post(self):
        if not current_user.has_role('admin'):
            flash('Permission Denied','error')
            return redirect(url_for('auth.login'))
        data=get_data()
        lot=Parking_lot.query.filter_by(id=data['lot_id']).first()
        for spot in lot.spots:
            if spot.is_reserved:
                if request.is_json:
                    return jsonify({'message':'The Lot is Currently in USe'})
                flash('The Lot is Currently in Use','error')
                return redirect(url_for('main.admin'))
        db.session.delete(lot)
        db.session.commit()
        return redirect(url_for('main.admin'))


#spots class
@auth_required('session')
@main.route('/spot')
def spot():
    if not current_user.has_role('admin'):
        flash('Permission Denied','error')
        return redirect(url_for('auth.login'))
    data=get_data()
    spot=Parking_spot.query.filter_by(id=data['spot_id']).first()
    lot=spot.lot
    rspot=spot.reserved.first()
        

    return render_template('spot.html',spot=spot,lot=lot)
class Delete_Spot(Resource):
    @auth_required('session')
    def post(self):
        if not current_user.has_role('admin'):
            flash('Permission Denied','error')
            return redirect(url_for('auth.login'))
        
        data=get_data()
        spot=Parking_spot.query.filter_by(id=data['spot_id']).first()
        if spot.is_reserved:
            if request.is_json:
                return jsonify({'message':'Spot is Currently in Use'})
            flash('Spot Currently in Use','error')
            return redirect(url_for('main.admin_spot'))
        lot=spot.lot
        lot.avg_price=((int(lot.avg_price)*int(lot.max_spot))-int(spot.price_per_hour))/(int(lot.max_spot)-1)
        lot.max_spot-=1
        db.session.delete(spot)
        db.session.commit()
        flash('Spot is Deleted ','success')
        return redirect(url_for('main.admin_spot'))
    

#user dashboard 
@auth_required('session')
@main.route('/user_dashboard',methods=['POST','GET'])
def user_dashboard():
    data=get_data()
    if not current_user.is_authenticated:
        return redirect('/login')
        
    if str(current_user.id) != data['user_id']:
        #print(current_user.id,data['user_id'],sep=',')
        flash('Permission Denied','error')
        return redirect(url_for('auth.login'))
        
    user=User.query.filter_by(id=data['user_id']).first()
    
    user_spot=user.spot.filter_by(is_released=False).all()
    lots=Parking_lot.query.all()
    return render_template('user_dashboard.html',user=user,user_spot=user_spot,lots=lots)




        

#parking records
        
class Park(Resource):
    @auth_required('session')
    def get(self):
        data=get_data()
        if str(current_user.id) != data['user_id']:
            flash('Permission Denied','error')
            return redirect(url_for('auth.login'))
        reserved_spot=Reserved_spot.query.filter_by(id=data['reserved_spot_id']).first()
        spot=reserved_spot.spot
        if reserved_spot.parked:
           
           return Response(render_template('park.html',spot=spot,user_id=data['user_id'],rspot=reserved_spot),mimetype='text/html')
        else:
            return Response(render_template('park_in.html',spot=spot,user_id=data['user_id'],reserved_spot_id=data['reserved_spot_id']),mimetype='text/html')
    
    @auth_required('session')
    def post(self):
        Data=get_data()
        if str(current_user.id) != Data['user_id']:
            flash('Permission Denied','error')
            return redirect(url_for('auth.login'))
        fields=['user_id','Rserved Spot ID','Spot ID','Vehicle Company','Vehicle No Plate']
        message=check(Data,fields)
        if message:
            flash(f"{message}",'error')
            return redirect(url_for('user_dashboard',user_id=Data['user_id']))
        Data['user_id']=int(Data['user_id'])
        Data['Reserved Spot ID']=int(Data['Reserved Spot ID'])
        Data['SPot ID']=int(Data['Spot ID'])
    

        reserved_spot=Reserved_spot.query.filter_by(id=Data['Reserved Spot ID']).first() 
        user=User.query.filter_by(id=Data['user_id']).first()

        if not reserved_spot.parked:
            
            reserved_spot.vehicle_company=Data['Vehicle Company']
            reserved_spot.vehicle_no_plate=Data['Vehicle No Plate']
            reserved_spot.parked=True
            spot_data=reserved_spot.data.order_by(Spot_data.starting_timestamp.asc()).all()
            data=spot_data[-1]
            data.vehicle_company=Data['Vehicle Company']
            data.vehicle_no_plate=Data['Vehicle No Plate']
        
            db.session.commit()
            if request.is_json:
                return jsonify({'message':'Parked Successfully'})
            flash('Parked successfully','success')
            return redirect(url_for('main.user_dashboard',user_id=Data['user_id']))
        else:
            reserved_spot.parked=False
        
            data=reserved_spot.data.order_by(Spot_data.starting_timestamp.asc()).all()
        
            spot_data=data[-1]
            spot_data.ending_timestamp=datetime.now()
            db.session.flush()
            total_hours=abs(spot_data.starting_timestamp-spot_data.ending_timestamp).total_seconds()/3600
            price=reserved_spot.price_per_hour
            total_price=round(total_hours*price,2)
        
            spot_data.price_till_now=total_price
            new_spot_data=Spot_data(rspot_id=reserved_spot.id,user_id=user.id,spot_id=reserved_spot.spot_id)
            db.session.add(new_spot_data)
            db.session.commit()
            if request.is_json:
                return jsonify({'message':'Parked Out Succesfully'})
            flash('Parked Out Successfully','success')
            return redirect(url_for('main.user_dashboard',user_id=Data['user_id']))




class Release_Spot(Resource):
    @auth_required('session')
    def get(self):
        data=get_data()
        if str(current_user.id) != data['user_id']:
            return redirect(url_for('auth.login'))
        
        reserved_spot=Reserved_spot.query.filter_by(id=data['reserved_spot_id']).first()
        spot=reserved_spot.spot
        spot_data=reserved_spot.data.order_by(Spot_data.starting_timestamp.asc()).all()
        #calculate the total price
        starting=spot_data[0]
        start=starting.starting_timestamp.date()
        ending_timestamp=datetime.now()
        end=ending_timestamp.date()
        total_hours=abs(starting.starting_timestamp-ending_timestamp).total_seconds()/3600
        price=reserved_spot.price_per_hour
        total_price=round(total_hours*price,1)
        
        return Response(render_template('release_spot.html',user_id=data['user_id'],reserved_spot_id=data['reserved_spot_id'],total_price=total_price,ending_timestamp=ending_timestamp,start=start,end=end,address=spot.lot.address),mimetype='text/html')
    @auth_required('session')
    def post(self):
        Data=get_data()
        if str(current_user.id) != Data['user_id']:
            return redirect(url_for('auth.login'))
        fields=['reserved_spot_id','user_id','ending','price']
        message=check(Data,fields)
        if message:
            flash(f"{message}",'error')
            return redirect(url_for('main.user_dashboard',user_id=Data['user_id']))
        Data['reserved_spot_id']=int(Data['reserved_spot_id'])
        
        Data['ending']=datetime.strptime(Data['ending'],'%Y-%m-%d %H:%M:%S.%f')
        #Data['price']=int(Data['price'])

        reserved_spot=Reserved_spot.query.filter_by(id=Data['reserved_spot_id']).first()
        reserved_spot.ending_timestamp=Data['ending']
        spot=reserved_spot.spot
        spot_data=reserved_spot.data.order_by(Spot_data.starting_timestamp.asc()).all()
        if  not reserved_spot.parked:
            reserved_spot.is_released=True
            reserved_spot.total_price=Data['price']
            spot.is_reserved=False
            data=spot_data[-1]
            
            price=round(
                ((abs(data.starting_timestamp-Data['ending']).total_seconds())/3600)*reserved_spot.price_per_hour,1
            )
            data.price_till_now=price
            data.ending_timestamp=Data['ending']
            db.session.commit()
            print(Data['user_id'])
            if request.is_json:
                return jsonify({'message':'Spot Released Successfully'})
            flash('Spot Relesed Successfully','success')
            return redirect(url_for('main.user_dashboard',user_id=Data['user_id']))
        else:
            reserved_spot.is_released=True
            reserved_spot.total_price=Data['price']
            spot.is_reserved=False
            data=spot_data[-1]
            price=round(
                ((abs(data.starting_timestamp-Data['ending']).total_seconds())/3600)*reserved_spot.price_per_hour,1
            )
            data.price_till_now=price
            data.ending_timestamp=Data['ending']
            db.session.commit()
            if request.is_json:
                return jsonify({'message':'Spot Released Successfully'})
            flash('Spot Relesed Successfully','success')
            return redirect(url_for('main.user_dashboard',user_id=Data['user_id']))





        
        
    
        
@auth_required('session')
@main.route('/profile')
def profile():
    data=get_data()
    if str(current_user.id) != data['user_id']:
        return redirect(url_for('auth.login'))
    
    user=User.query.filter_by(id=data['user_id']).first()
    
    return render_template('profile.html',user=user)


class Password(Resource):
    @auth_required('session')
    def get(self):
        data=get_data()
        if str(current_user.id) != data['user_id']:
            return redirect(url_for('auth.login'))
        user=User.query.filter_by(id=data['user_id']).first()

    
        return Response(render_template('password.html',user=user),mimetype='text/html')
    @auth_required('session')
    def post(self):
        Data=get_data()
        if str(current_user.id) != Data['user_id']:
            return redirect(url_for('auth.login'))
        fields=['user_id','current_password','new_password','re_password']
        message=check(Data,fields)
        if message:
            flash(f"{message}",'error')
            return redirect(url_for('auth.register'))
        user=User.query.filter_by(id=Data['user_id']).first()
        if Data['re_password'] !=Data['new_password']:
            flash('Please Check Entered New Password')
            return redirect(url_for('main.password',user_id=Data['user_id']))
        if check_password_hash(user.password,Data['current_password']):
            
            hash_password=generate_password_hash(Data['new_password'],salt_length=16)
            user.password=hash_password
            db.session.commit()
            flash('password changed successfully','success')
            if request.is_json:
                return jsonify({'message':'Password Changed Successfully'})
            return redirect(url_for('main.user_dashboard',user_id=Data['user_id']))
        flash('wrong password','error')
        if request.is_json:
            return jsonify({'message':'Please Check Entered Detailes'})
        
        return redirect(url_for('main.profile',user_id=Data['user_id']))
    
class User_Info(Resource):
    def get(self):
        data=get_data()
        user=User.query.filter_by(id=data['user_id']).first()
        reserved_spot=user.spot.order_by(Reserved_spot.id.asc()).all()
        role=(current_user.roles)[0].name
       
        return Response(render_template('user_info.html',role=role,user=user,reserved_spot=reserved_spot),mimetype='text/html')
  
class Chart(Resource):
    def get(self):
        #user vs no of their reserved_spot
        data1={}
        data1['labels']=[]
        data1['values']=[]
        users=User.query.filter(User.roles.any(name ='user')).all()
        for user in users:
            data1['labels'].append(user.name)
            data1['values'].append(len(user.spot.all()))
        # active vs inactive users
        data4={}
        data4['labels']=[]
        data4['values']=[]
    
        active_user=User.query.filter(User.roles.any(name='user'),User.is_online==True).all()
        inactive_user=User.query.filter(User.roles.any(name='user') ,User.is_online==False).all()
        data4['labels']=['Active Use','Inactive User']
        data4['values']=[len(active_user),len(inactive_user)]
        print(data4)
 

        #no of spot per parking_lot
        data2={}
        data2['labels']=[]
        data2['values']=[]
        lots=Parking_lot.query.all()
        for lot in lots:
            data2['labels'].append(lot.id)
            data2['values'].append(len(lot.spots.all()))
        


        # no of reserved_spot per perking_lot
        data3={}
        data3['labels']=[]
        data3['values']=[]
        lots=Parking_lot.query.all()
        for lot in lots:
            data3['labels'].append(lot.id)
            count=0
            for spot in lot.spots:
                if spot.is_reserved:
                    count+=1
            
            data3['values'].append(count)
       


        #income coming from per lot
        data5={}
        data5['labels']=[]
        data5['values']=[]
        lots=Parking_lot.query.all()
        for lot in lots:
            data5['labels'].append(lot.id)
            spots=lot.spots.all()
            count=0
            for spot in spots:
                if spot.is_reserved :
                    print('spot is reserved')
                    rspot=spot.reserved.first()
                    start=rspot.starting_timestamp
                    if rspot.is_released:
                        count+=rspot.total_price
                    else:
                        price=round(
                            (((abs(start-datetime.now())).total_seconds())/3600)*rspot.price_per_hour,1
                        )
                        count+=price
            data5['values'].append(count)

     
        data6={}
        data6['labels']=[]
        data6['values']=[]
        lots=Parking_lot.query.all()
        for lot in lots:
            data6['labels'].append(lot.id)
            data6['values'].append(lot.avg_price)
        data={'chart1':data1,'chart2':data2,'chart3':data3,'chart4':data4,'chart5':data5,'chart6':data6}
        return jsonify(data)

class Spot_Info(Resource):
    def get(self):
        data=get_data()
        spot=Reserved_spot.query.filter_by(spot_id=data['spot_id']).first()
        lot=Parking_spot.query.filter_by(id=data['spot_id']).first().lot
        if not spot:
            flash('Spot is Not Reserved Once Till Now','error')
            return redirect(url_for('main.admin_spot'))
        spot=spot.data.all()
        

        
        print(spot,lot,sep=',')
        return Response(render_template('spot_info.html',rspots=spot,lot=lot),mimetype='text/html')


@auth.route('/logout')
@auth_required('session')
def logout():
    data=get_data()
    if current_user.has_role('admin'):
        
        logout_user()
        flash('Admin Logout successfully','success')
        return redirect(url_for('auth.login'))

    elif str(current_user.id) != data['user_id']:
        flash('Permission Denied','error')
        return redirect(url_for('auth.login'))
    else:
        current_user.is_online=False
        current_user.last_seen=datetime.now()
   
        logout_user()
        db.session.commit()
        
        flash('User Logout Successfully','success')
        return redirect(url_for('auth.login'))


        
        
            

            
            
        

            
            
            
                



        
#class Forget_Password(Resource):
#    def get(self):

#auth=Blueprint('auth',__name__)
#main=Blueprint('main',__name__)
#auth_api=Api(auth)
#main_api=Api(main)

auth_api.add_resource(Register,'/register')

main_api.add_resource(Book,'/book')

main_api.add_resource(Add_Lot,'/add_lot')
main_api.add_resource(Delete_Lot,'/delete_lot')
main_api.add_resource(Edit_Lot,'/edit_lot')

main_api.add_resource(Book_Spot,'/book_spot')
main_api.add_resource(Park, '/park')
main_api.add_resource(Release_Spot,'/release_spot')

main_api.add_resource(Password,'/password')
main_api.add_resource(Search,'/search')

main_api.add_resource(Delete_Spot,'/delete_spot')
main_api.add_resource(User_Info,'/user_info')
main_api.add_resource(Spot_Info,'/spot_info')
main_api.add_resource(Chart,'/chart')

main_api.add_resource(Download_User,'/download_user')
main_api.add_resource(Download_Lot,'/download_lot')
main_api.add_resource(Download_Spot,'/download_spot')
