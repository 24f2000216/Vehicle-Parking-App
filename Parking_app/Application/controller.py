from flask import request,render_template,redirect,url_for,flash,Blueprint,Response,jsonify,current_app,session
from werkzeug.security import generate_password_hash,check_password_hash
from Application.model import db,User,Role,Parking_lot,Parking_spot,Reserved_spot,Spot_data,Token
from flask_security import login_required,current_user,auth_required
from flask_security.utils import login_user,logout_user
from flask_restful import Api,Resource
from flask_mail import Mail,Message
from datetime import datetime,timedelta
import random
import csv
import io


auth=Blueprint('auth',__name__)
main=Blueprint('main',__name__)

auth_api=Api(auth)
main_api=Api(main)

mail=Mail()

#simple return request data
def get_data():
    data={}
    if request.is_json:
        data.update(request.json)
    else:
        data.update(request.args.to_dict())
        data.update(request.form.to_dict())
        
    return data

#check if all parameter are present and are not empty
def check(data:dict,fields:list ):
    for key in fields:
        if key not in data.keys():
            return f"Please Enter {key}"
        else:
            if not data[key].strip() :
                return f"The Enter {key}  is Invalid"

def check_token(token):
    token=Token.query.filter_by(token=token).first()
    if not token:
        message='Permission Denied: Token Not Found'
        return f"{message}"
    elif token.used:
        message='Permission denied: Token is already usedd'
        return f"{message}"
    elif (token.expiry_time-datetime.now()).total_seconds() < 0:
        message="Permission denied: Token Expired"
        return f"{message}"
    return "Correct Token"

#first set_up Authentication routes
@auth.route('/login',methods=['POST','GET'])
def login():
    if request.method=='POST':
        data=get_data()
        fields=['User Name','Password']
        message=check(data,fields)
        if message:
            if request.is_json:
                return jsonify({"message": "Check Entered Details"}),400
            flash(f"{message}",'error')
            return redirect(url_for('auth.login'))
        user=User.query.filter_by(user_name=data['User Name']).first()
        if user:
            if not user.is_verified:
                if request.is_json:
                    return jsonify({"message":'User is Not Verified,PLease Verify'}),403
                flash('Please Verify Your Account First','error')
                return redirect(url_for('auth.login'))
            
            if check_password_hash(user.password,data['Password']):
                if  not user.active:
                    if request.is_json:
                        return jsonify({"message":'User is Bloacked By Admin'}),403
                    flash('Sorry But You Are Blocked By The Admin','error')
                    return redirect(url_for('auth.login'))
                
                elif user.roles==['admin']:
                    login_user(user)
                    #return to admin dashboard
                    if request.is_json:
                        return jsonify({"message":'Admin logged in'}),200
                    return redirect(url_for('main.admin'))
                #return to user dashboard
                else:
                    user.is_online=True
                    db.session.commit()
                    login_user(user)
                    if request.is_json:
                        return jsonify({"message":'User logged in'}),200
                    return redirect(url_for('main.user_dashboard',user_id=user.id))
            #wrong password
            if request.is_json:
                return jsonify({"message":'Wrong Password'}),403
            flash('Wrong password','error')
            return redirect(url_for('auth.login'))
        #user don't exist
        if request.is_json:
            return jsonify({"message":'User don\'t exist,Please Register First' }),401
        flash("User don't exist",'error')
        return redirect(url_for('auth.register'))

    if request.is_json:
        return jsonify({"message":"NOt Allowed"}),200
    return render_template('/Basic/login.html')






class Register(Resource):
    def get(self):
        return Response(render_template('/Basic/register.html'),mimetype='text/html')
    def post(self):
       
        data=get_data()
       
        fields=['User Name','Name','Email','Password','Address','Pincode','Contact']
      
        message=check(data,fields)

        if message:
            if request.is_json:
                return {'message ':f"{message}"},400
            flash(f"{message}",'error')
            return redirect(url_for('auth.register'))
       
        user_datastore=current_app.user_datastore
      
        #check if user already exist
        user1=user_datastore.find_user(email=data['Email'])
      
        if user1:
            if request.is_json:
                response={"message":'User  Already Exist'}
                return response,409
            flash('Already Have Account with This Email','error')
            return redirect(url_for('auth.login'))
        
        #check if is User Name is Already Taken or not
        user2=user_datastore.find_user(user_name=data['User Name'])
        if user2:
            name=''
            for i in range(1,4):
                name=data['User Name']+str(random.randint(1,999))
                if not user_datastore.find_user(user_name=name):
                   if request.is_json:
                       response={"message":f"User Name is already Taken,Please Try- {name}"}
                       return response,409
                   flash(f"User Name:{data['User Name']} is Already Taken Try,{name}",'error')
                   return redirect(url_for('auth.register'))
            
        hash_password=generate_password_hash(data['Password'],salt_length=16)
        user=user_datastore.create_user(user_name=data['User Name'],name=data['Name'],email=data['Email'],password=hash_password,contact=data['Contact'],address=data['Address'],pincode=data['Pincode'])
        user_role=user_datastore.find_role('user')
        user_datastore.add_role_to_user(user,user_role)
   
        db.session.commit()
        if request.is_json:
            return {"message":'User is created'},201
        flash('user successfully created','success')
        return redirect(url_for('auth.login'))

@main.route('/')
def home():
    return render_template('/Basic/home.html')   



@auth_required('session')
@main.route('/admin',methods=['POST','GET'])
def admin():
    print( not current_user.has_role('admin'))
    if  not current_user.has_role('admin'):
        if request.is_json:
            return jsonify({"message":"Permission Denied"}),403
        flash('Access Denied','error'),401
        return  redirect(url_for('auth.login'))
    
    user_datastore=current_app.user_datastore
    if request.method=='POST':
        data=get_data()
        field=['user_id']
        message=check(data,field)
        if message:
            if request.is_json:
                return jsonify({"message":"Please Enter User ID"}),400
            flash("Please Enter User ID",'error')
            return redirect(url_for('main.admin'))
        #for bloacking and un blocking users
        user=user_datastore.find_user(id=data['user_id'])
        
        if not user:
            if request.is_json:
                return jsonify({"message":"User Don't exist"}),400
            flash("User dont Exist",'error')
            return redirect(url_for('main.admin'))
        
        if user.id == 1:
            if request.is_json:
                return jsonify({"message":"Admin Can't be Blocked"}),409
            flash("Admin Can't be Bloacked",'error')
            return redirect(url_for('main.admin'))
        if user.active:
            user.active=False
            if request.is_json:
                return jsonify({"message":"User is Blocked"}),200
        else:
            user.active=True
            if request.is_json:
                return jsonify({"message":"User is Un-Blocked"}),200  
        db.session.commit()
        return redirect(url_for('main.admin'))
 
    user_role=user_datastore.find_role('user')
    users=user_role.users
    Total_users=len(user_role.users)
    Total_lots=len(Parking_lot.query.all())
    Total_spots=len(Parking_spot.query.all())
    Total_reserved_spot=len(Reserved_spot.query.all())
        
    return render_template('/Admin/admin_dashboard.html',users=users,Total_users=Total_users,Total_lots=Total_lots,Total_spots=Total_spots,Total_reserved_spot=Total_reserved_spot)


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
    return render_template('/Admin/admin_lot.html',lots=lots,users=users,Total_users=Total_users,Total_lots=Total_lots,Total_spots=Total_spots,Total_reserved_spot=Total_reserved_spot)
    
@auth_required('session')
@main.route('/admin_spot')
def admin_spot():
    if  not current_user.has_role('admin'):
        flash('Access Denied','error')
        return  redirect(url_for('auth.login'))
    lots=Parking_lot.query.all()
    return render_template('/Admin/admin_spot.html',lots=lots)
    

class Book(Resource):
    @auth_required('session')
    def post(self):
        #firstly check the current user
        if  not current_user.has_role('admin'):
            if request.is_json:
                return {"message":"Permission Denied"},403
            flash('Access Denied','error')
            return  redirect(url_for('auth.login'))
        

        data=get_data()
        field=['spot_id']
        message=check(data,field)
        if message:
            if request.is_json:
                return {"message":"Please Enter Spot ID"},400
            flash("Please Enter Spot ID",'error')
            return redirect(url_for('auth.admin_spot'))

        spot=Parking_spot.query.filter_by(id=data['spot_id']).first()
        if not spot:
            return {"message":"Spot Don't exist"},400
        if spot.is_reserved:
            if request.is_json:
                return {"message":"Spot is Already Reserved"},400
            flash("Spot is Already Reserved",'error')
            return redirect(url_for('main.admin_spot'))
        if spot.is_booked:
            spot.is_booked=False
            flash('Spot is Released','success')
            if request.is_json:
                return {'message':'Spot is Released'},200
        else:
            spot.is_booked=True
            flash('Spot is Alloted','success')
            if request.is_json:
                return {'message':'Spot is Alloted'},200
        db.session.commit()
        return redirect(url_for('main.admin_spot'))


class Book_Spot(Resource):
    @auth_required('session')
    def post(self):
        Data=get_data()
        fields=['lot_id','user_id']
        message=check(Data,fields)
        if message:
            if request.is_json:
                return {"message":"Check Entered Details"},400
            flash('Please Check Entered Details')
            return redirect(url_for('main.user_dashboard',user_id=Data['user_id']))
       #check if the user is not change url parameters
        if str(current_user.id) != Data['user_id']:
            if request.is_json:
                return {"message":"Permission Denied"},403
            flash('Permission Denied','error')
            return redirect(url_for('auth.login'))
        
        #Data['user_id']=int(Data['user_id'])
        #Data['lot_id']=int(Data['lot_id'])

        lot=Parking_lot.query.filter_by(id=Data['lot_id']).first()
        if not lot:
            if request.is_json:
                return {"message":"Invalid Lot ID"},400
            flash("Invalid Lot ID")
            return redirect(url_for('main.user_dashboard',user_id=Data['user_id']))
        spots=lot.spots.all()
        
        #loop thorought available spot to get a free spot
        for avspot in spots:
            #if the available spot is not reserved or booked
            if not avspot.is_reserved and not avspot.is_booked:
                spot=avspot
                
                reserved_spot=Reserved_spot(spot_id=spot.id,user_id=Data['user_id'])
                db.session.add(reserved_spot)
                db.session.flush()
                spot_data=Spot_data(rspot_id=reserved_spot.id)
                spot.is_reserved=True
                db.session.add(reserved_spot)
                db.session.add(spot_data)
                db.session.commit()
          
                if request.is_json:
                    return {'message':'Spot is Booked'},200
                flash('Spot is Booked','success')
                return redirect(url_for('main.user_dashboard',user_id=Data['user_id']))
  
        if request.is_json:
            return {"message":'All Spot Are Occupied'},409
        flash('All Spots Are Occupied','error')
        return redirect(url_for('main.user_dashboard',user_id=Data['user_id']))
            


#extra functionality classes  
@auth_required('session')
@main.route('/search')
def search():
    if not current_user.has_role('admin'):
        flash('Permission Denied','error')
        return redirect(url_for('auth.login'))
    data=get_data()
    field=['key']
    message=check(data,field)
    if message:
        flash("Check Entered Details",'error')
        return redirect(url_for('main.admin'))
    
    
    users=User.query.filter_by(user_name=data['key']).all()
    lots=Parking_lot.query.filter_by(location=data['key']).all()
    spot=Parking_spot.query.filter_by(id=data['key']).first()

    return render_template('/Admin/search.html',users=users,lots=lots,spot=spot)
    
    
class Download_User(Resource):
    @auth_required('session')
    def get(self):
        if not current_user.has_role('admin'):
            return {"message":"Permission Denied"},403
            
        data=[]
        
        users=User.query.filter(User.roles.any(Role.name=='user')).all()
        for user in users:
            data.append(dict(user.give_data()))
    
        fieldnames=['User Name','Name','Email','Contact Details','Registered Date','Registered Time',"Verified Status"]
        output=io.StringIO()
        download=csv.DictWriter(output,fieldnames=fieldnames)
        download.writeheader()
        download.writerows(data)
        
       

        return Response(output.getvalue(),mimetype='text/csv',headers={'Content-Deposition':'attackment;filname=download.csv'})
        

class Download_Lot(Resource):
    @auth_required('session')
    def get(self):  
        if not current_user.has_role('admin'):
            return {"message":"Permission Denied"},403
        data=[]
        lots=Parking_lot.query.all()
        for lot in lots: 
            data.append(dict(lot.give_data()))
        
        fieldnames=['Lot ID','Lot Location','Lot Address','Lot Pincode','Created on','Created At','Lot Average Price','Lot Maximum Spot']
        output=io.StringIO()
        download=csv.DictWriter(output,fieldnames=fieldnames)
        download.writeheader()
        download.writerows(data)
    
        return Response(output.getvalue(),mimetype='text/csv',headers={'Content-Deposition':'attackment;filname=download.csv'})
        
class Download_Spot(Resource):
    @auth_required('session')
    def get(self):
        if not current_user.has_role('admin'):
            return {"message":"Permission Denied"},403
            
        data=[]
        reserved_spots=Reserved_spot.query.all()
        for reserved_spot in reserved_spots:
            data.append(dict(reserved_spot.give_data()))
       
        fieldnames=['Reserved Spot ID','Spot ID',"Name",'Email','Contact','Spot Alloted Date','Spot Alloted Time','Spot Release Date','Spot Release Time','Spot Price']
        output=io.StringIO()
        download=csv.DictWriter(output,fieldnames=fieldnames)
        download.writeheader()
        download.writerows(data)
    
        return Response(output.getvalue(),mimetype='text/csv',headers={'Content-Deposition':'attackment;filname=download.csv'})
        

# lot classes  

@auth_required('session')
@main.route('/lot')
def lot():
    if not current_user.has_role('admin'):
        if request.args:
            return jsonify({"message":"Permission Denied"}),403
        flash('Permission Denied','error')
        return redirect(url_for('auth.login'))
    data=get_data()
    field=['lot_id']
    message=check(data,field)
    if message:
        if not (data.keys() is None):
            return jsonify({"message":"Please Entered Lot ID"}),400
        flash("Please Enter Lot ID",'error')
        return redirect(url_for("main.admin_lot"))
    lot=Parking_lot.query.filter_by(id=data['lot_id']).first()
    if not lot:
        if request.args:
            return jsonify({"message":"Invalid Lot ID"}),400
    if request.accept_mimetypes.accept_json and not request.accept_mimetypes.accept_html:
        return jsonify({"message":{"Lot ID":lot.id,"Lot Location":lot.location,"Lot Address":lot.address,"Lot Pincode":lot.pin_code,"Number of Spot":lot.max_spot,"Lot Avg Price":lot.avg_price}}),200
    return render_template('/Lot/lot.html',lot=lot)


class Edit_Lot(Resource):
    @auth_required('session')
    def get(self):
        if not current_user.has_role('admin'):
            flash('Permission Denied','error')
            return redirect(url_for('auth.login'))
        data=get_data()
        lot=Parking_lot.query.filter_by(id=data['lot_id']).first()
        return Response(render_template('/Lot/edit_lot.html',lot=lot),mimetype='text/html')
    @auth_required('session')
    def post(self):
        if not current_user.has_role('admin'):
            if request.is_json:
                return {"message":"Permission Denied"},403
            flash('Permission Denied','error')
            return redirect(url_for('auth.login'))
        
        Data=get_data()
        
        fields=['Lot_ID','Spot','Price']
        message=check(Data,fields)
        if message:
            if request.is_json:
                return {"message":'Check Enter Details'},400
            flash(f"{message}",'error')
            return redirect('/admin')
        

        #Data['Lot_ID']=int(Data['Lot_ID'])
        #Data['Spot']=int(Data['Spot'])
        #Data['Price']=int(Data['Price'])
        
        lot=Parking_lot.query.filter_by(id=Data['Lot_ID']).first()
        if not lot:
            if request.is_json:
                return {"message":"Invalid Lot ID"},400
            flash("Check Entered Details")
            return redirect(url_for('main.admin_lot'))
        for i in range(int(Data['Spot'])):
            new_spot=Parking_spot(price_per_hour=Data['Price'],lot_id=Data['Lot_ID'])
            db.session.add(new_spot)
        count=0
        total_price=0
        for spot in lot.spots:
            count+=1
            total_price+=int(spot.price_per_hour)
        lot.avg_price=total_price//count
        lot.max_spot+=int(Data['Spot'])
        db.session.commit()
        if request.is_json:
            return {'message':'Changes Done Successfully'},200
        return redirect(url_for('main.admin_lot'))



class Add_Lot(Resource):
    @auth_required('session')
    def get(self):
        if not current_user.has_role('admin'):
            flash('Permission Denied','error')
            return redirect(url_for('auth.login'))
        return Response(render_template('/Lot/add_lot.html'),mimetype='text/html')
    @auth_required('session')
    def post(self):
        if not current_user.has_role('admin'):
            if request.is_json:
                return {"message":"Permission Denied"},403
            flash('Permission Denied','error')
            return redirect(url_for('auth.login'))

        Data=get_data()
        fields=['Pincode','Price','Spot','Location','Address']
        message=check(Data,fields)
        if message:
            if request.is_json:
                return {"message":"Check Entered Details"},400
            flash(f"{message}",'error')
            return redirect('/admin')
       
        #Data['Price']=int(Data['Price'])
        #Data['Spot']=int(Data['Spot'])
        #check if user input is none
       

        new_lot=Parking_lot(location=Data['Location'],address=Data['Address'],pin_code=Data['Pincode'],avg_price=Data['Price'],max_spot=Data['Spot'])
        db.session.add(new_lot)
        db.session.flush()
        
        #now created spot as per the max spot
        for i in range(int(Data['Spot'])):
            new_spot=Parking_spot(price_per_hour=Data['Price'],lot_id=new_lot.id)
            db.session.add(new_spot)
        db.session.commit()
        if request.is_json:
            return {'message':'Lot is Successfully created'},200
        
        users=User.query.filter_by(pincode=Data['Pincode']).all()
        for user in users:
            try:                                                                 
                msg=Message(subject='We Open Up Near You',sender=current_app.config['MAIL_USERNAME'],recipients=[user.email])
                msg.body=(
                    f"How Are You Doing?\n"
                    f"Don't You Get The News Yet?\n"
                    f"We Are Hear In Your City!\n"
                    f"With Reasonalble Price Check It Out\n"
                )
                mail.send(msg)
            except :
                flash('Something Went Wrong Chech Network Connection','error')
                return redirect(url_for('main.admin_lot'))


        flash('Lot is Created','success')
        return redirect(url_for('main.admin_lot'))

       

class Delete_Lot(Resource):
    @auth_required('session')
    def post(self):
        if not current_user.has_role('admin'):
            if request.is_json:
                return {"message":"Permission Denied"},403
            flash('Permission Denied','error')
            return redirect(url_for('auth.login'))
        data=get_data()
        field=['lot_id']
        message=check(data,field)
        if message:
            if request.is_json:
                return {"message":"Please Enter Lot ID"},400
            flash("Please Enter Lot ID",'error')
            return redirect(url_for('main.admin_lot'))

        lot=Parking_lot.query.filter_by(id=data['lot_id']).first()
        if not lot:
            if request.is_json:
                return {"message":"Entered Lot ID is Invalid"},400
            flash("Entered Lot ID is Invalid",'error')
            return redirect(url_for('main.admin_lot'))
        for spot in lot.spots:
            if spot.is_reserved:
                if request.is_json:
                    return {'message':'The Lot is Currently in Use'},409
                flash('The Lot is Currently in Use','error')
                return redirect(url_for('main.admin'))
        db.session.delete(lot)
        db.session.commit()
        if request.is_json:
            return {"message":'Lot is Deleted successfully'},200
        return redirect(url_for('main.admin_lot'))


#spots class
@auth_required('session')
@main.route('/spot')
def spot():
    if not current_user.has_role('admin'):
        if request.args:
            return jsonify({"message":"Permission Denied"}),403
        flash('Permission Denied','error')
        return redirect(url_for('auth.login'))
    data=get_data()
    field=['spot_id']
    message=check(data,field)
    if message:
        if "spot_id" not in data.keys():
            return jsonify({"message":"Please Enter Spot ID"}),400
        flash("Please Enter Spot ID",'error')
    spot=Parking_spot.query.filter_by(id=data['spot_id']).first()
    if not spot:
        if request.args:
            return jsonify({"message":"Invalid Spot ID"}),400
        flash('Invalid Spot ID','error')
        return redirect(url_for('main.admin_spot'))
    if request.accept_mimetypes.accept_json and not request.accept_mimetypes.accept_html:
        if spot.is_reserved:
            return jsonify({"Lot ID":spot.lot.id,"Spot ID":spot.id,"Reserved ID":spot.reserved.first().id,"Spot Location":spot.lot.location,"Spot Address":spot.lot.address,"Spot Price":spot.price_per_hour,"Reserved By":spot.reserved.first().user.user_name}),200
        return jsonify({"Lot ID":spot.lot.id,"Spot ID":spot.id,"Status":"Not Reserved","Spot Location":spot.lot.location,"Spot Address":spot.lot.address,"Spot Price":spot.price_per_hour})
    lot=spot.lot
    rspot=spot.reserved.first()
    return render_template('/Spot/spot.html',spot=spot,lot=lot)
class Delete_Spot(Resource):
    @auth_required('session')
    def post(self):
        if not current_user.has_role('admin'):
            if request.is_json:
                return {"message":"Permission Denied"},403
            flash('Permission Denied','error')
            return redirect(url_for('auth.login'))
        
        data=get_data()
        field=['spot_id']
        message=check(data,field)
        if message:
            if request.is_json:
                return {"message":"Please Enter Spot ID"},400
            flash("Please Enter Spot ID")
            return redirect(url_for('main.admin_spot'))
        spot=Parking_spot.query.filter_by(id=data['spot_id']).first()
        if not spot:
            if request.is_json:
                return {"message":"Invalid Spot ID"},400
            flash("Invalid Spot ID",'error')
            return redirect(url_for('main.admin_lot'))
        if spot.is_reserved or spot.is_booked:
            if request.is_json:
                return {'message':'Spot is Currently in Use'},409
            flash('Spot Currently in Use','error')
            return redirect(url_for('main.admin_spot'))
        lot=spot.lot
        lot.avg_price=((int(lot.avg_price)*int(lot.max_spot))-int(spot.price_per_hour))/(int(lot.max_spot)-1)
        lot.max_spot-=1
        db.session.delete(spot)
        db.session.commit()
        if request.is_json:
            return {"message":"Spot Is Deleted"},200
        flash('Spot is Deleted ','success')
        return redirect(url_for('main.admin_spot'))
    

#user dashboard 
@auth_required('session')
@main.route('/user_dashboard')
def user_dashboard():
    data=get_data()
        
    if str(current_user.id) != data['user_id']:
        flash('Permission Denied','error')
        return redirect(url_for('auth.login'))
        
    user=User.query.filter_by(id=data['user_id']).first()
    if not user:
        flash("Entered User ID is Invalid",'error')
        return redirect(url_for('main.user_dashboard'))
    user_spot=user.spot.filter_by(is_released=False).all()
    lots=Parking_lot.query.all()
    return render_template('/User/user_dashboard.html',user=user,user_spot=user_spot,lots=lots)




        

#parking records
@auth_required('session')
@main.route('/park',methods=['POST','GET'])
def park():
    if request.method=='GET':
        data=get_data()
        fields=['user_id','reserved_spot_id']
        message=check(data,fields)
        if message:
            if request.accept_mimetypes.accept_json and not request.accept_mimetypes.accept_html:
                return jsonify({"message":"Check Entered Details"}),400
            flash("Check Entered Details",'error')
            return redirect(url_for('auth.login'))
        if str(current_user.id) != data['user_id']:
            if request.args:
                return jsonify({"message":"Permission Denied"}),403      
            flash('Permission Denied','error')
            return redirect(url_for('auth.login'))
        reserved_spot=Reserved_spot.query.filter_by(id=data['reserved_spot_id']).first()
        if not reserved_spot :
            if request.args:
                return jsonify({"message":"Reserved ID is Invalid"})
            flash("Reseverd Spot ID is Invalid",'error')
            return redirect(url_for('main.user_dashboard',user_id=data['user_id']))
        elif int(reserved_spot.user.id) != current_user.id:
            if request.args:
                return jsonify({"message":"Permission Denied"}),403
            flash("Permission Denied",'error')
            return redirect(url_for('main.user_dashboard',user_id=data['user_id']))
        elif reserved_spot.is_released:
        
            if request.args:
                return jsonify({'message':"Spot is Already Released"}),400
            flash("Spot is Alraed Released",'error')
            return redirect(url_for('main.user_dashboard',user_id=data['user_id']))
        
        spot=reserved_spot.spot
        if reserved_spot.parked:
           if request.accept_mimetypes.accept_json and not request.accept_mimetypes.accept_html:
               return jsonify({"Reserved ID":reserved_spot.id,"Spot ID":spot.id,"Spot Location":spot.lot.location,"Spot Address":spot.lot.address,"Parked Vehicle":reserved_spot.vehicle_company,"Number Plate":reserved_spot.vehicle_no_plate}),200
           return render_template('/Spot/park.html',spot=spot,user_id=data['user_id'],rspot=reserved_spot)
        else:
            if request.accept_mimetypes.accept_json and not request.accept_mimetypes.accept_html:
                return jsonify({"Reserved ID":reserved_spot.id,"Spot ID":spot.id,"Spot Location":spot.lot.location,"Spot Address":spot.lot.address,"Parked Vehicle":"Vehicle Is Not Parked","Number Plate":"Vehicle is Not Parked"}),200
            return render_template('/Spot/park_in.html',spot=spot,user_id=data['user_id'],reserved_spot_id=data['reserved_spot_id'])
    
    elif request.method=='POST':
        Data=get_data()
        
        if 'user_id' not in Data.keys() or 'Reserved_Spot_ID' not in Data.keys():
            if request.is_json:
                return jsonify({"message":"Check Entered Details"}),400
            flash("Check Entered Details",'error')
            return redirect(url_for('main.user_dashboard',user_id=data['user_id']))
        if str(current_user.id) != Data['user_id']:
            if request.is_json:
                return jsonify({"message":"Permission Denied"}),403
            flash('Permission Denied','error')
            return redirect(url_for('auth.login'))
       # Data['user_id']=int(Data['user_id'])
       # Data['Reserved_Spot_ID']=int(Data['Reserved_Spot_ID'])
        #Data['Spot_ID']=int(Data['Spot_ID'])
        reserved_spot=Reserved_spot.query.filter_by(id=Data['Reserved_Spot_ID']).first() 
        user=User.query.filter_by(id=Data['user_id']).first()
        if not reserved_spot :
            if request.is_json:
                return jsonify({"message":"Reserved ID is Invalid"})
            flash("Reseverd Spot ID is Invalid",'error')
            return redirect(url_for('main.user_dashboard',user_id=data['user_id']))
        elif int(reserved_spot.user.id) != current_user.id:
            if request.is_json:
                return jsonify({"message":"Permission Denied"}),403
            flash("Permission Denied",'error')
            return redirect(url_for('main.user_dashboard',user_id=Data['user_id']))
        elif reserved_spot.is_released:
            if request.is_json:
                return jsonify({'message':"Spot is Already Released"}),400
            flash("Spot is Alraed Released",'error')
            return redirect(url_for('main.user_dashboard',user_id=data['user_id']))
        
        
        if not reserved_spot.parked:
            Data=get_data()
            fields=['user_id','Reserved_Spot_ID','Vehicle_Company','Vehicle_No_Plate']
            message=check(Data,fields)
            if message:
                if request.is_json:
                    if "Vehicle_Company"  not in Data.keys() or "Vehicle_No_Plate"  not in Data.keys():
                        return jsonify({"message":"Spot is Vacant Please Enter Vehicle Comany and Number Plate For Parking"}),400
                flash("Please Check Entered Details",'error')
                return redirect(url_for('main.user_dashboard',user_id=Data['user_id']))
            reserved_spot.vehicle_company=Data['Vehicle_Company']
            reserved_spot.vehicle_no_plate=Data['Vehicle_No_Plate']
            reserved_spot.parked=True
            spot_data=reserved_spot.data.order_by(Spot_data.starting_timestamp.asc()).all()
            data=spot_data[-1]
            data.vehicle_company=Data['Vehicle_Company']
            data.vehicle_no_plate=Data['Vehicle_No_Plate']
        
            db.session.commit()
            if request.is_json:
                return jsonify({'message':'Parked Successfully'}),200
            flash('Parked successfully','success')
            return redirect(url_for('main.user_dashboard',user_id=Data['user_id']))
        else:
            Data=get_data()
            fields=['user_id','Reserved_Spot_ID']
            message=check(Data,fields)
            if message:
                if request.is_json:
                    if "Vehicle_Comapany" in Data.keys() or "Vehilce_No _Plate" in Data.keys():
                        return jsonify({"message":"Vehicle is Alrady Parked"}),400
                    else:
                        return jsonify({"message":"Check Entered Details"}),400
                if "Vehicle_Comapany" in Data.keys() or "Vehilce_No _Plate" in Data.keys():
                    flash("Vehicle is Alrady Parke",'error')
                    return redirect(url_for('main.user_dashboard',user_id=Data['user_id']))
                else:
                    flash("Check Entered Details",'error')
                    return redirect(url_for('main.user_dashboard',user_id=Data['user_id']))
            reserved_spot.parked=False
            reserved_spot.vehicle_company="Spot is Vacant"
            reserved_spot.vehicle_no_plate="Spot is Vacant"
            data=reserved_spot.data.order_by(Spot_data.starting_timestamp.asc()).all()
            spot_data=data[-1]
            spot_data.ending_timestamp=datetime.now()
            db.session.flush()
            total_hours=abs(spot_data.starting_timestamp-spot_data.ending_timestamp).total_seconds()/3600
            price=reserved_spot.spot.price_per_hour
            total_price=round(total_hours*price,2)
        
            spot_data.price_till_now=total_price
            new_spot_data=Spot_data(rspot_id=reserved_spot.id)
            db.session.add(new_spot_data)
            db.session.commit()
          
            if request.is_json:
                return jsonify({'message':'Parked Out Succesfully'}),200
            flash('Parked Out Successfully','success')
            return redirect(url_for('main.user_dashboard',user_id=Data['user_id']))





@auth_required('session')
@main.route('/release_spot',methods=['POST','GET'])
def release_spot():
    if request.method=='GET':
        data=get_data()
        fields=['user_id','reserved_spot_id']
        message=check(data,fields)
        if message:
            if request.accept_mimetypes.accept_json and not request.accept_mimetypes.accept_html:
                if 'user_id' not in data.keys():
                    return jsonify({"message":"Please Enter User ID"}),400
                
                return jsonify({"message":"Check Entered Details"}),400
            if 'user_id' not in data.keys():
                flash("Please login First",'error')
                return redirect(url_for('auth.login'))
            flash("Check Entered Details",'error')
            return redirect(url_for('main.user_dashboard',user_id=data['user_id']))
        if str(current_user.id) != data['user_id']:
            if request.accept_mimetypes.accept_json and not request.accept_mimetypes.accept_html:
                return jsonify({'message':"Permission Denied User ID"}),403
            flash("Permission Denied User ID",'error')
            return redirect(url_for('auth.login'))
        reserved_spot=Reserved_spot.query.filter_by(id=data['reserved_spot_id']).first()
        
        if not reserved_spot:

            if request.accept_mimetypes.accept_json and not request.accept_mimetypes.accept_html:
                return jsonify({"message":'Invalid Reserved ID'}),400
            flash("Invalid Reserved ID",'error')
            return redirect(url_for('main.user_dashboard',user_id=data['user_id']))
        elif int(reserved_spot.user.id) != current_user.id:
            if request.args:
                return jsonify({"message":"Please Enter Your Own Reserved ID"}),403
            flash("Please Enter Your Own Reserved ID",'error')
            return redirect(url_for('main.user_dashboard',user_id=data['user_id']))
        elif reserved_spot.is_released:
            if request.accept_mimetypes.accept_json and not request.accept_mimetypes.accept_html:
                return jsonify({"message":"Spot Is Already Released"}),400
            flash("Spot Is Already Released",'error')
            return redirect(url_for('main.user_dashboard',user_id=data['user_id']))
        spot=reserved_spot.spot
        spot_data=reserved_spot.data.order_by(Spot_data.starting_timestamp.asc()).all()
        #calculate the total price
        starting=spot_data[0]
        start=starting.starting_timestamp.date()
        end=datetime.now().date()
        total_hours=abs(starting.starting_timestamp-datetime.now()).total_seconds()/3600
        price=reserved_spot.spot.price_per_hour
        total_price=round(total_hours*price,1)
       
        if request.accept_mimetypes.accept_json and not request.accept_mimetypes.accept_html:
            return jsonify({"user_id":data['user_id'],
                           "reserved_spot_id":data['reserved_spot_id'],
                           "total_price":total_price,
                           "start":start,
                           "end":end,
                           "address":spot.lot.address}),200
        return render_template('/Spot/release_spot.html',user_id=data['user_id'],reserved_spot_id=data['reserved_spot_id'],total_price=total_price,start=start,end=end,address=spot.lot.address)
    elif request.method=='POST':
        ending_timestamp=datetime.now()
        Data=get_data()
        fields=['reserved_spot_id','user_id']
        message=check(Data,fields)
        if message:
            if request.is_json:
                return jsonify({"message":"Check Entered Details"}),400
            flash('Check Entered Details','error')
            return redirect(url_for('main.user_dashboard',user_id=Data['user_id']))
        if str(current_user.id) != Data['user_id']:
            if request.is_json:
                return jsonify({'message':"Permission Denied"}),403
            return redirect(url_for('auth.login'))
        #Data['reserved_spot_id']=int(Data['reserved_spot_id']
        #Data['price']=int(Data['price'])
        reserved_spot=Reserved_spot.query.filter_by(id=Data['reserved_spot_id']).first()
        if not reserved_spot:
            if request.is_json:
                return jsonify({"message":"Entered Reserved Spot ID is Invalid"}),400
            flash('Entered Reserved Spot ID is Invalid','error')
            return redirect(url_for('main.user_dashboard',user_id=Data['user_id']))
        elif int(reserved_spot.user.id) != current_user.id:
            if request.is_json:
                return jsonify({"message":"Please Enter Your Own Reserved Spot ID"}),403
            flash("Please Enter Your Own Reserved Spot ID",'error')
            return redirect(url_for('main.user_dashboard',user_id=Data['user_id']))
        if reserved_spot.is_released:
            if request.is_json:
                return jsonify({"message":"Spot is Already Released"}),400
            flash("Spot is Already Released",'error')
            return redirect(url_for('main.user_dashboard',user_id=data['user_id']))
        
        spot_data=reserved_spot.data.order_by(Spot_data.starting_timestamp.asc()).all()
        data=spot_data[-1]   
        price=round(
            ((abs(data.starting_timestamp-ending_timestamp).total_seconds())/3600)*reserved_spot.spot.price_per_hour,1
        )
        data.price_till_now=price
        data.ending_timestamp=ending_timestamp

        
        total_price=round(
            ((abs(reserved_spot.starting_timestamp-ending_timestamp).total_seconds())/3600)*reserved_spot.spot.price_per_hour,1
        )
        reserved_spot.is_released=True
        reserved_spot.ending_timestamp=ending_timestamp
        reserved_spot.spot.is_reserved=False
        reserved_spot.total_price=total_price
        db.session.commit()
        
        if request.is_json:
            return jsonify({'message':'Spot Released Successfully'}),200
        flash('Spot Relesed Successfully','success')
        return redirect(url_for('main.user_dashboard',user_id=Data['user_id']))
       
@auth_required('session')
@main.route('/profile')
def profile():
    data=get_data()
    field=['user_id']
    message=check(data,field)
    if message:
        if not request.args.get('user_id'):
            return jsonify({'message':"Please Enter User ID"}),400
        flash("Please Entered User ID",'error')
        return redirect(url_for('auth.login'))
    try:
        if str(current_user.id) != data['user_id'] and not(current_user.has_role('admin')):
            if request.args:
                return jsonify({"message":"Permission Denied"}),403
            flash("Permission Denied",'error')
            return redirect(url_for('auth.login'))
        
    except:
        if request.args:
            return jsonify({"message":"Please Log In First"}),400
        flash("Please Log In First",'error')
        return redirect(url_for('auth.login'))

    user=User.query.filter_by(id=data['user_id']).first()
    if not user:
        if request.args:
            return jsonify({"message":"Entered User ID is Invalid"}),400
        flash("Entered User ID is Invalid",'error')
    if current_user.has_role('admin'):
        key=True
    else:
        key=False
    
    if request.accept_mimetypes.accept_json and not request.accept_mimetypes.accept_html:
        return jsonify({"User Name":user.user_name,"Name":user.name,"Email":user.email,"User Contact":user.contact,"User Address":user.address,"User Pincode":user.pincode}),200
    return render_template('User/profile.html',user=user,key=key)


class Password(Resource):
    @auth_required('session')
    def get(self):
        data=get_data()
        if str(current_user.id) != data['user_id'] and not(current_user.has_role('admin')):
            return redirect(url_for('auth.login'))
        user=User.query.filter_by(id=data['user_id']).first()
        return Response(render_template('/Password/password.html',user=user),mimetype='text/html')
    @auth_required('session')
    def post(self):
        Data=get_data()
        fields=['user_id','current_password','new_password',"re_password"]
        message=check(Data,fields)
        if message:
            if request.is_json:
                return {"message":"Check Your Entered Details"},400
            flash('Check Entered Details','error')
            return redirect(url_for('main.profile',user_id=Data['user_id']))
        if str(current_user.id) != Data['user_id'] and not(current_user.has_role('admin')):
            if request.is_json:
                return {"message":"Permission Denied"},403
            flash("Permission Denied",'error')
            return redirect(url_for('auth.login'))
       
        user=User.query.filter_by(id=Data['user_id']).first()
        if Data['re_password'] !=Data['new_password']:
            if request.is_json:
                return {"message":"Check Re Entered Password"},400
            flash('Please Check Entered New Password','error')
            return redirect(url_for('auth.password',user_id=Data['user_id']))
        if check_password_hash(user.password,Data['current_password']):
            
            hash_password=generate_password_hash(Data['new_password'],salt_length=16)
            user.password=hash_password
            db.session.commit()
            flash('password changed successfully','success')
            if request.is_json:
                return {'message':'Password Changed Successfully'},200
            return redirect(url_for('main.user_dashboard',user_id=Data['user_id']))
        if request.is_json:
            return {'message':'Wrong Password'},400
        flash('wrong password','error')
        return redirect(url_for('main.profile',user_id=Data['user_id']))
    

@auth_required('session')
@main.route('/user_info')
def user_info():
    data=get_data()
    if str(current_user.id) != data['user_id'] and not(current_user.has_role('admin')):
        flash('Permission Denied')
        return redirect(url_for('auth.login'))
    user=User.query.filter_by(id=data['user_id']).first()
    reserved_spot=user.spot.order_by(Reserved_spot.id.asc()).all()
    role=(current_user.roles)[0].name
    return Response(render_template('/Info/user_info.html',role=role,user=user,reserved_spot=reserved_spot),mimetype='text/html')
  
class Chart(Resource):
    def get(self):
        if not current_user.has_role('admin'):
           return {"message":"Permission Denied"},403
        #user vs no of their reserved_spot
        data1={}
        data1['labels']=[]
        data1['values']=[]
        users=User.query.filter(User.roles.any(name ='user')).all()
        for user in users:
            data1['labels'].append(user.user_name)
            data1['values'].append(len(user.spot.all()))
        # active vs inactive users
        data4={}
        data4['labels']=[]
        data4['values']=[]
        active_user=User.query.filter(User.roles.any(name='user'),User.is_online==True).all()
        inactive_user=User.query.filter(User.roles.any(name='user') ,User.is_online==False).all()
        data4['labels']=['Active Use','Inactive User']
        data4['values']=[len(active_user),len(inactive_user)]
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
                    rspot=spot.reserved.first()
                    start=rspot.starting_timestamp
                    if rspot.is_released:
                        count+=rspot.total_price
                    else:
                        price=round(
                            (((abs(start-datetime.now())).total_seconds())/3600)*rspot.spot.price_per_hour,1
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
        return (data),200


@auth_required('session')
@main.route('/spot_info')
def spot_info():
    if not(current_user.has_role('admin')):
        flash('Permission Denied')
        return redirect(url_for('auth.login'))
    data=get_data()
    field=['spot_id']
    message=check(data,field)
    if message:
        flash("Check Entered Details",'error')
        return redirect(url_for('admin_spot'))
    rspots=Reserved_spot.query.filter_by(spot_id=data['spot_id']).all()
    lot=Parking_spot.query.filter_by(id=data['spot_id']).first().lot
    if not spot:
        flash('Spot is Not Reserved Once Till Now','error')
        return redirect(url_for('main.admin_spot'))
    
    return Response(render_template('/Info/spot_info.html',rspots=rspots,lot=lot),mimetype='text/html')
        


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


@auth.route('/verification',methods=['POST','GET'])
def verification():
    if request.method=='POST':
        data=get_data()
        field=['Email']  
        message=check(data,field)
        if message:
            if request.is_json:
                return jsonify({"message":'Please Enter Email'}),400
            flash('PLease Enter Email','error')
            return redirect(url_for('verification'))
        user=User.query.filter_by(email=data['Email']).first()
        if not user:
            if request.is_json:
                return jsonify({"message":'User Don\'t exist,Please Register First'}),400
            flash('Please Register First','error')
            return redirect(url_for('auth.register'))
        if user.is_verified:
            if request.is_json:
                return jsonify({"message":'User is Already Verified'}),400
            flash('User is Already Verified','error')
            return redirect(url_for('auth.login'))
        token=random.randint(100000,999999)
        otp=random.randint(100000,999999)
        token=Token(user_id=user.id,token=token,otp=otp,expiry_time=datetime.now()+timedelta(minutes=5))
        db.session.add(token)
        db.session.commit()
        msg=Message(subject='OTP Verification',sender=current_app.config['MAIL_USERNAME'],recipients=[user.email])
        msg.body=(
            f"Your One Time OTP :{otp}\n"
            f"The OTP will Expired in 5 Minutes\n"
        )
        mail.send(msg)
   
        try:
            mail.send(msg)
            if request.is_json:
                return jsonify({"message":f"Token Successfully Generated,Your Token is :{token.token}"}),200
            return redirect(url_for('auth.otp_verify',token=token.token))
        except:
            if request.is_json:
                return jsonify({"message":"Something went Wrong Please Try Again"}),200
            flash('Something Wrong Happen PLease Check The Entered Email','error')
            return redirect(url_for('auth.verification'))
        
    return Response(render_template('/Verification/Verification.html'),mimetype='text/html')



@auth.route('/otp_verify/<token>',methods=['POST','GET'])
def otp_verify(token):  
    message=check_token(token)
    if message!="Correct Token":
        if request.is_json:
            return jsonify({"message":f"{message}"}),401
        flash(f"{message}",'error')
        return redirect(url_for('auth.verification'))
    token=Token.query.filter_by(token=token).first()

    user=User.query.filter_by(id=token.user_id).first()
    if user.is_verified:
        flash('User is Already Verified','error')
        return redirect(url_for('auth.login'))   
    if request.method=='POST':
        if not request.is_json:
            data=get_data()
            fields=['0','1','2','3','4','5']
            message=check(data,fields)
            if message:
                flash("Check Entered OTP",'error')
                return redirect(url_for('auth.otp_verify',token=token))
            otp=''
            for key in data:
                otp+=data[key]
        else:
            data=get_data()
            field=['OTP']
            message=check(data,field)
            if message:
                return jsonify({"message":"Enter OTP"}),400
            otp=data['OTP']
        
       
        if otp !=token.otp:
            if request.is_json:
                return jsonify({"message":'Wrong OTP'}),401
            flash('Wrong OTP','error')
            return redirect(url_for('auth.otp_verify',token=token.token))
        else:
           
            user.is_verified=True
            token.used=True
            db.session.commit()
            if request.is_json:
                return jsonify({"message":'User is Verified'}),200
           
            flash('Verification completed successfully','success')
            return redirect(url_for('auth.login'))
    
          
        
    return render_template('/Verification/opt.html',token=token.token)

       
       
        
       
        
@auth.route('/forget_password_verification', methods=['POST','GET'])
def forget_password_verification():
    if request.method=='POST':
        data=get_data()
        fields=['Email']
        message=check(data,fields)
        if message:
            if request.is_json:
                return jsonify({"massage":"Enter Email"}),400
            flash("Enter Email",'error')
            return redirect(url_for('main.forget_password_verification'))

        
        user=User.query.filter_by(email=data['Email']).first()

        if not user:
            if request.is_json:
                return jsonify({"message":"Entered Email is Invalid"}),400
            flash('Entered Email is Invalid','error')
            return redirect(url_for('auth.login'))
        if not user.is_verified:
            if request.is_json:
                return jsonify({"message":"Please Verify First"}),400
            flash("Please Verify First",'error')
            return redirect(url_for('auth.login'))
       

        otp=random.randint(100000,999999)
        token=random.randint(100000,999999) 
        token=Token(user_id=user.id,expiry_time=datetime.now()+timedelta(minutes=5),token=token,otp=otp)    
        db.session.add(token)
        db.session.commit()
       
        msg=Message(subject='Forget Password',sender=current_app.config['MAIL_USERNAME'],recipients=[user.email])
        msg.body=(
            f"Your One Time OTP :{otp}\n"
            f"The Otp Will Expired in 5 Minutes"
        )
        try:
            mail.send(msg)
            if request.is_json:
                return jsonify({"message":f"Token Successfully Generated,Your Token is :{token.token}"}),200
            return redirect(url_for('auth.forget_password_otp',token=token.token))
        except :
            flash('Somethin went wrong Please check The Provided Email','error')
            return redirect(url_for('auth.forget_password_verification'))
    
    return render_template('/Password/forget_password_verification.html')    
        

@auth.route('/forget_password_otp/<token>',methods=['POST','GET'])
def forget_password_otp(token):
    message=check_token(token)
    if message!="Correct Token":
        if request.is_json:
            return jsonify({"message":f"{message}"}),401
        flash(f"{message}",'error')
        return redirect(url_for('auth.forget_password_verification'))
    
    
     
    if request.method=='POST':
        if not request.is_json:
            data=get_data()
            fields=['0','1','2','3','4','5']
            message=check(data,fields)
            if message:
                flash("Check Entered OTP",'error')
                return redirect(url_for('auth.otp_verify',token=token))
            otp=''
            for key in data:
                otp+=data[key]
        else:
            data=get_data()
            field=['OTP']
            message=check(data,field)
            if message:
                return jsonify({"message":"Enter OTP"}),400
            otp=data['OTP']
        
        
        token=Token.query.filter_by(token=token).first()
        user=User.query.filter_by(id=token.user_id).first()
        token.token=str(random.randint(100000,999999))
        if otp!=token.otp:
            if request.is_json:
                return jsonify({"message":"Permission Denied Worng OTP"}),401
            flash('Wrong OTP','error')
            return redirect(url_for('auth.forget_password_otp',token=token.token))
        
        token.expiry_time=datetime.now()+timedelta(minutes=5)
        db.session.commit()
        if request.is_json:
            return jsonify({"message":f"Corrent OTP, Your Token is {token.token}"}),200
        return redirect(url_for('auth.forget_password',token=token.token))
    
    return render_template('/Password/forget_password_otp.html',token=token)
        
        
    
@auth.route('/forget_password/<token>',methods=['POST','GET'])
def forget_password(token):
    message=check_token(token)
    if message!="Correct Token":
        if request.is_json:
            return jsonify({"message":f"{message}"}),401
        flash(f"{message}",'error')
        return redirect(url_for('auth.forget_password_verification'))
    
        
    if request.method=='POST':
        data=get_data()
        fields=['New_Password','Re_Type_Password']
        message=check(data,fields)
        if message:
            if request.is_json:
                return jsonify({"message":"Check Rntered Details"}),400
            flash("Check Entered Details",'error')
            return redirect(url_for('auth.forget_password',token=token.token))
       
        token=Token.query.filter_by(token=token).first()
        if data['New_Password'] !=data['Re_Type_Password']:
            if request.is_json:
                return jsonify({"message":"Please Check The Entered Passwords"}),400
            flash('Please Check The Entered Passwords','error')
            return redirect(url_for('auth.forget_password',token=token.token))
        
        user=User.query.filter_by(id=token.user_id).first()
        user.password=generate_password_hash(data['New_Password'],salt_length=16)
        token.used=True
        db.session.commit()
        if request.is_json:
            return  jsonify({"message":"Password Changed Successfully"}),200
        try:
            msg=Message(subject='Your Password Was Chnaged',sender=current_app.config['MAIL_USERNAME'],recipients=[user.email])
            msg.body=(
                f"Your Password Was Changed"
            )
            mail.send(msg)
            flash('Password Chnaged Successfully','success')
            return redirect(url_for('auth.login'))
        except:
            flash('Something Went Wrong','error')
            return redirect(url_for('auth.login'))
    return (render_template('/Password/forget_password.html',token=token))


     

        

            
            
        

            
            
            
                



        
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


auth_api.add_resource(Password,'/password')


main_api.add_resource(Delete_Spot,'/delete_spot')

main_api.add_resource(Chart,'/chart')

main_api.add_resource(Download_User,'/download_user')
main_api.add_resource(Download_Lot,'/download_lot')
main_api.add_resource(Download_Spot,'/download_spot')
