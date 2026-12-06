-- O dump insere turma/curso/vinculo com ids explícitos, então as sequences ficam em 1
-- e o próximo INSERT sem id colide com a chave primária. Aqui alinhamos as sequences.
SELECT setval('universidade.seq_turma', COALESCE((SELECT MAX(id_turma) FROM universidade.turma), 1));
SELECT setval(pg_get_serial_sequence('universidade.curso', 'idcurso'), COALESCE((SELECT MAX(idcurso) FROM universidade.curso), 1));
SELECT setval(pg_get_serial_sequence('universidade.vinculo', 'idvinculo'), COALESCE((SELECT MAX(idvinculo) FROM universidade.vinculo), 1));
