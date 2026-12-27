CREATE ROLE webos_live_management;
GRANT USAGE ON SCHEMA webos_management TO webos_live_management;
BEGIN;
insert into webos_identity.account(subject,username,password_hash,created) select n,n,'disabled',1 from unnest(array['meterqa','reviewer','treasurer','stranger']) n;
insert into webos_identity.registered_session select repeat(left(subject,1),43),md5(subject)::uuid,subject,generation,2100000000,repeat('a',43),repeat('b',43) from webos_identity.account;
insert into webos_management.am_role values ('administrator'),('moderator');
insert into webos_management.am_membership values ('treasurer','administrator'),('reviewer','administrator'),('stranger','moderator');
insert into webos_ledger.treasury values(1,'treasurer');
insert into webos_ledger.wallet values ('treasury',null,'treasury');
with op as (insert into webos_ledger.operations(reference,kind,amount,description,status,created_at,finished_at) values ('treasury:issuance','issue',9000000000000000000,'Treasury','posted',1,1) returning seq)
insert into webos_ledger.movements(operation,destination,amount) select seq,'treasury',9000000000000000000 from op;
insert into webos_ledger.signup_entitlement values ('meterqa',10000000);
select webos_ledger.signup_credit('meterqa') is not null;
commit;
