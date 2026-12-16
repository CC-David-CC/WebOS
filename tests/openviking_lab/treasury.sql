BEGIN;
INSERT INTO webos_ledger.treasury VALUES(1,:'owner_subject');
INSERT INTO webos_ledger.wallet VALUES('treasury',null,'treasury');
WITH op AS (INSERT INTO webos_ledger.operations(reference,kind,amount,description,status,created_at,finished_at)
VALUES ('treasury:issuance','issue',9000000000000000000,'Disposable test issuance','posted',1,1) RETURNING seq)
INSERT INTO webos_ledger.movements(operation,destination,amount) SELECT seq,'treasury',9000000000000000000 FROM op;
COMMIT;
