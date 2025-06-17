from flask import request,render_template,redirect,url_for,flash,Blueprint
from werkzeug.security import generate_password_hash,check_password_hash
from Application.model import db,User,Parking_lot,Parking_spot,Reserved_spot,Spot_data
from datetime import datetime,timezone

auth=Blueprint('auth',__name__)
main=Blueprint('main',__name__)

#first set_up Authentication routes
@auth.route('/login',methods=['POST','GET'])
def login():
    if request.method=='POST':
        email=request.form.get('email')
        password=request.form.get('password')
    
        #search for user in database
        user=User.query.filter_by(email=email).first()
        #print(check_password_hash(user.password,password))
        if user:#if either the user not exist or the entered password is wrong then flash massage
            if check_password_hash(user.password,password):
                if user.role=='Admin':
                    return redirect(url_for('main.admin_dashboard'))
                
                return redirect(url_for('main.dashboard',id=user.id))
            flash('Wrong Password','error')
            return redirect(url_for('auth.login'))
        flash('user not exist','error')
        return redirect(url_for('auth.login'))
    return render_template('login.html')

@auth.route('/register',methods=['POST','GET'])
def register():
    if request.method=='POST':
        name=request.form.get('name')
        email=request.form.get('email')
        password=request.form.get('password')
        print('successfully got data from the fomr')

        hash_pass=generate_password_hash(password,salt_length=16)
        print(hash_pass)
        
        #check if the user already exist
        user=User.query.filter_by(email=email).first()
        print(user)
        print('check user already exist')
        if user:
            flash('User Alredy exist','error')
            return redirect(url_for('auth.register'))
        #if user not exist means a new user
        print('creating user object')
        new_user=User(name=name,email=email,password=hash_pass)
        print('user object created')
        db.session.add(new_user)
        print('add in session')
        db.session.commit()
        flash('Registration successfull','success')
        return redirect(url_for('auth.login'))
    return render_template('register.html')


#set main routes
@main.route('/')
def home():
    return render_template('home.html')

@main.route('/dashboard/<id>',methods=['POST','GET'])
def dashboard(id):
    id=id
    user=User.query.filter_by(id=id).first()#user object
    reserved_by=user.spot.all()

    lots=Parking_lot.query.all()
    if request.method=='POST':
        release=request.form.get('release')#lot id
        park=request.form.get('park')
        add=request.form.get('add')#lot id
    
        if add:
            #lot id-->add
            
            spot=Parking_lot.query.filter_by(id=add).first().spots.filter_by(is_reserved=False).first()
        
            

            reserved=Reserved_spot(price_per_hour=spot.price_per_hour,spot_id=spot.id,user_id=user.id)
            
            
            
            db.session.add(reserved)
            db.session.flush()
            data=Spot_data(rspot_id=reserved.id,spot_id=reserved.spot_id,user_id=reserved.user_id)
            
            db.session.add(data)
            spot.is_reserved=True
            db.session.commit()
            return redirect(url_for('main.dashboard',id=id))
            '''elif release:
            rspot=Reserved_spot.query.filter_by(id=release).first()
            spot=Parking_spot.query.filter_by(id=release).first()
            data=rspot.data.all()[-1]
    
            db.session.execute(db.delete(Reserved_spot).where(Reserved_spot.id==rspot.id))

            data.ending_timestamp=datetime.now()
            
            spot.is_reserved=False
            db.session.commit()
            return redirect(url_for('main.dashboard',id=id))'''
        elif park:
            rspot=Reserved_spot.query.filter_by(id=park).first()
            print(rspot.parked)
            if rspot.parked==True:
                
                print('goinng in wrong loop')
                data=list(rspot.data)[-1]
            
                rspot.parked=False
                data.ending_timestamp=datetime.now()
                
                db.session.commit()
                return redirect(url_for('main.dashboard',id=id))
            else:
                print('creating track object')
                data=Spot_data(rspot_id=rspot.id,user_id=id,spot_id=rspot.spot_id,starting_timestamp=datetime.now())
                db.session.add(data)
                rspot.parked=True
                
                
                db.session.commit()
                return redirect(url_for('main.dashboard',id=id))
    return render_template('dashboard.html',lots=lots,reserved=reserved_by,id=id)

@main.route('/admin_dashboard')
def admin_dashboard():
    users=User.query.filter_by(role='user').all()
    lots=Parking_lot.query.all()

    spots=Parking_spot.query.all()
    return render_template('admin_dashboard.html',users=users,lots=lots)

@main.route('/lot',methods=['POST','GET'])
def lot():
    lot_id=request.args.get('lot_id')
    lot=Parking_lot.query.filter_by(id=lot_id).first()

    if request.method=='POST':
        lot=request.form.get('id')
        lot=Parking_lot.query.filter_by(id=lot).first()
        db.session.delete(lot)
        db.session.commit()
        return redirect(url_for('main.admin_dashboard'))

    return render_template('lot.html',lot=lot)


@main.route('/add_lot',methods=['POST','GET'])
def add_lot():
    if request.method=='POST':
        print('fetching data')
        address=request.form.get('address')
        pin_code=request.form.get('pin_code')
        max_spot=request.form.get('max_spot')
        price_per_hour=request.form.get('price_per_hour')
        print('data fetch completed')

        new_lot=Parking_lot(address=address,pin_code=pin_code,max_spot=max_spot)
        db.session.add(new_lot)
        print('lot added in database')
        db.session.flush()
        for i in range(int(max_spot)):
            new_spot=Parking_spot(price_per_hour=price_per_hour,lot_id=new_lot.id)
            print('spot added in database')
            db.session.add(new_spot)
        
        db.session.commit()
        print('successfully commited the data')
        return redirect(url_for('main.admin_dashboard'))
    return render_template('add_lot.html')


@main.route('/add_spot',methods=['POST','GET'])
def add_spot():
    lot_id=request.args.get('lot_id')
    
    if request.method=='POST':

        id=request.form.get('lot_id')
        lot=Parking_lot.query.filter_by(id=id).first()
    
        price=request.form.get('price')
        spot_no=request.form.get('spot')
        for i in range(int(spot_no)):
            new_spot=Parking_spot(price_per_hour=price,lot_id=id)
            db.session.add(new_spot)
        lot.max_spot=lot.max_spot+int(spot_no)
        db.session.commit()
        return redirect(url_for('main.admin_dashboard'))
    return render_template('add_spot.html',lot_id=lot_id)

@main.route('/user_info/<id>')
def user_info(id):
    id=id
    user=User.query.filter_by(id=id).first()
    data=user.data
    print(data)
    return render_template('user_info.html',data=data,user=user)

@main.route('/payment',methods=['POST','GET'])
def payment():
    id=request.args.get('id')
    spot=request.args.get('spot')
    rspot=Reserved_spot.query.filter_by(id=spot).first()
    user=User.query.filter_by(id=id).first()
    data=user.data.filter_by(rspot_id=spot).all()
    price_of_spot=rspot.price_per_hour
    total_hours=0
    start=(data[0]).starting_timestamp
    end=datetime.now()
    total_hours+=abs(start-end).total_seconds()/3600
    
        
    if request.method=='POST':
        print(data[-1])
        data[-1].total_price=price_of_spot*total_hours
        spot=rspot.spot
        spot.is_reserved=False
        db.session.delete(rspot)
        db.session.commit()
        return redirect(url_for('main.dashboard',id=id))



    
        

        
    
    return render_template('payment.html',id=id,spot=spot,price=price_of_spot*total_hours)