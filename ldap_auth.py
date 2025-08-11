from ldap3 import Server, Connection, ALL, SIMPLE, SUBTREE

LDAP_SERVER = 'ldap://ldap:389'
BASE_DN = 'ou=users,dc=devlab,dc=local'
LDAP_USER_ATTR = 'cn'   # o "cn"
ALLOWED_GROUP_DN = ['cn=admins,ou=groups,dc=devlab,dc=local','cn=devops,ou=groups,dc=devlab,dc=local']  # Grupo permitido

def authenticate_user(username, password):
    user_dn = f'{LDAP_USER_ATTR}={username},{BASE_DN}'
    server = Server(LDAP_SERVER, get_info=ALL)
    try:
        conn = Connection(server, user=user_dn, password=password, authentication=SIMPLE, auto_bind=True)

        # Verificar pertenencia a grupo
        conn.search(
            search_base=user_dn,
            search_filter='(objectClass=person)',
            search_scope=SUBTREE,
            attributes=['memberOf']
        )

        entry = conn.entries[0]
        groups = entry.memberOf if hasattr(entry, 'memberOf') else []
        for group in ALLOWED_GROUP_DN:
            if group in [str(g) for g in groups]:
                return True
    except Exception as e:
        print("LDAP Error:", e)
    return False