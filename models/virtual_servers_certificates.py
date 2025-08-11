from models import db
from datetime import datetime, timedelta
import json

class Virtual_Servers_Certificates(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    ltm_fqdn = db.Column(db.String(255))
    vip_name = db.Column(db.String(255))
    destination_address = db.Column(db.String(15))
    destination_port = db.Column(db.Integer)
    profiles = db.Column(db.JSON)
    default_pool = db.Column(db.String(255))
    pool_members_name = db.Column(db.JSON)
    pool_members_address = db.Column(db.JSON)
    common_name = db.Column(db.String(255))
    serial_number = db.Column(db.String(255))
    not_after = db.Column(db.DateTime)
    alt_name = db.Column(db.JSON)
    check_date = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    status = db.Column(db.String(20))

    def to_dict(self):
        return {
            'id': self.id,
            'ltm_fqdn': self.ltm_fqdn,
            'vip_name': self.vip_name,
            'destination_address': self.destination_address,
            'destination_port': self.destination_port,
            'profiles': self.profiles,
            'default_pool': self.default_pool,
            'pool_members_name': self.pool_members_name,
            'pool_members_address': self.pool_members_address,
            'common_name': self.common_name,
            'serial_number': self.serial_number,
            'not_after': self.not_after.isoformat(),
            'alt_name': self.alt_name,
            'check_date': self.check_date.isoformat(),
            'status': self.status
        }

    def get_one(self, vip_name):
        return db.session.query(Virtual_Servers_Certificates).filter_by(vip_name=vip_name).first()

    def get_one_cn(self, common_name):
        return db.session.query(Virtual_Servers_Certificates).filter_by(common_name=common_name).all()

    def get_all(self):
        return db.session.query(Virtual_Servers_Certificates).all()

    def get_counts_by_status(self):
        data = (db.session.query(Virtual_Servers_Certificates.status, db.func.count().label('count')).group_by(Virtual_Servers_Certificates.status).all())
        return [{'status': status, 'count': count} for status, count in data]


    def create(self, data):
        def parse_json_field(field):
            val = data.get(field)
            if isinstance(val, str):
                try:
                    return json.loads(val)
                except Exception:
                    return val
            return val

        new_vip = Virtual_Servers_Certificates(
            ltm_fqdn=data.get('ltm_fqdn'),
            vip_name=data.get('vip_name'),
            destination_address=data.get('destination_address'),
            destination_port=data.get('destination_port'),
            profiles=parse_json_field('profiles'),
            default_pool=data.get('default_pool'),
            pool_members_name=parse_json_field('pool_members_name'),
            pool_members_address=parse_json_field('pool_members_address'),
            common_name=data.get('common_name'),
            serial_number=data.get('serial_number'),
            not_after=datetime.fromisoformat(data.get('not_after')),
            alt_name=parse_json_field('alt_name')
        )
        now = datetime.now()
        delta = now + timedelta(days=30)
        cert_date = datetime.fromisoformat(data.get('not_after'))
        if cert_date <= now:
            new_vip.status = "Expired"
        elif now < cert_date <= delta:
            new_vip.status = "Expiring soon"
        elif cert_date > delta:
            new_vip.status = "Valid"
        db.session.add(new_vip)
        db.session.commit()
        return self.get_one(new_vip.vip_name)

