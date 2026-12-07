# Fonte alternativa de resultados — verificação experimental

O painel administrativo de Lotofácil permite selecionar Portal Caixa ou
API de terceiros (Guto Alves). É uma consulta sob demanda, somente leitura.
O endpoint existente aceita `provider=third_party`, com o mesmo controle
de acesso de administrador, validação de modalidade/concurso/data/dezenas
e comparação com o banco. A origem HTTPS e o hash SHA-256 dos bytes recebidos
são preservados; o resultado de terceiros nunca recebe confirmação oficial.
Se a fonte estiver atrás do último concurso local, a resposta sinaliza atraso.
Não se presume atualidade global mesmo quando a fonte coincide com o banco.

Consulta real em 07/12/2026:
- Portal Caixa retornou Lotofácil 3847 (06/12/2026).
- API Guto Alves retornou 3846 (04/12/2026) e HTTP 404 para 3847.
- As duas fontes coincidiram nas 15 dezenas e na data do concurso 3846.
- A API alternativa também respondeu a consultas de Mega-Sena e Quina.
- Outra fonte gratuita, free-apiloterias, retornou 3839; não foi integrada.
- Guidi devolveu HTTP 403; não foi integrado e não se tenta contornar a restrição.

Documentação da fonte: https://github.com/guto-alves/loterias-api.
Não foi comprovada autorização/afiliação oficial da Caixa, nem SLA. A integração
é experimental e não substitui a fonte oficial. Nenhum resultado de terceiros
é gravado automaticamente; o worker e os arquivos de importação oficiais
continuam inalterados. O agendamento diário e a implantação na nuvem exigem
homologação adicional, revisão das condições de uso e confirmação da atualidade.
