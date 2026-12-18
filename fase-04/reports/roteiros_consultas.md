# Roteiros das consultas encenadas — Fase 4 (módulo de áudio)

**Por que encenar:** não existe áudio público de consultas médicas em português. Estas gravações servem para **demonstrar o pipeline** (Azure Speech to Text → Text Analytics for Health → sentimento → medidas acústicas) com **gabarito conhecido**. Elas **não** servem para avaliação clínica. A detecção de alterações vocais é avaliada no TORGO, que tem rótulos reais.

## Como gravar

- **Equipamento:** celular ou fone com microfone, num cômodo silencioso (sem ventilador nem ar-condicionado ligado). Mantenha a mesma distância do microfone em todas as gravações.
- **Formato:** WAV, se o app permitir; M4A ou MP3 também servem. Um arquivo por gravação, com o nome indicado em cada roteiro.
- **Você lê os dois papéis**, com uma pausa de ~1 s entre as falas. **M** = médico, com voz sempre normal. **P** = paciente, com a voz indicada em cada roteiro.
- **Não leia as anotações entre colchetes**: elas são instruções de interpretação.
- **Gravações em par:** as consultas 2 e 3 são gravadas **duas vezes**, uma com a voz alterada e outra com **o mesmo texto em voz normal**. Assim, mesmo falante, mesmo texto e mesmo microfone: a única diferença é a alteração vocal, que é o que as medidas acústicas precisam isolar.
- **Total:** 6 gravações, cerca de 8 a 10 minutos de áudio.

---

## Consulta 1 — Controle (voz normal) · `consulta_01_controle`

**Voz do paciente:** normal, ritmo de conversa.

> **M:** Bom dia. O que trouxe o senhor aqui hoje?
>
> **P:** Bom dia, doutor. Estou com uma dor nas costas, na região lombar, há uns cinco dias. Começou depois que carreguei umas caixas pesadas na mudança.
>
> **M:** A dor desce para a perna? Formigamento, fraqueza?
>
> **P:** Não, fica só nas costas. Piora quando eu abaixo, mas melhora com repouso. Tomei dipirona 500 miligramas duas vezes ao dia e ajudou um pouco.
>
> **M:** Febre, perda de peso, alguma alteração para urinar?
>
> **P:** Nada disso. Estou dormindo bem e comendo normal. É só essa dor chata mesmo.
>
> **M:** Pelo exame, parece uma distensão muscular. Vamos manter a dipirona, fazer compressa morna e alongamentos leves. Se a dor descer para a perna ou aparecer fraqueza, o senhor volta antes.
>
> **P:** Combinado, doutor. Obrigado.

**Gabarito:**
- Sintomas: dor lombar (5 dias). Negados: irradiação, formigamento, fraqueza, febre, perda de peso, alteração urinária.
- Medicamento: dipirona 500 mg, 2× ao dia.
- Sentimento esperado: neutro ou levemente positivo.
- Alerta esperado: **nenhum**.

---

## Consulta 2 — Dificuldade respiratória · `consulta_02_dispneia` e `consulta_02_dispneia_normal`

**Voz do paciente (versão `dispneia`):** ofegante. Respire **audivelmente** a cada 3 ou 4 palavras, como se tivesse subido escadas. Frases entrecortadas, volume um pouco mais baixo.
**Versão `_normal`:** o mesmo texto, com voz normal.

> **M:** Boa tarde. O senhor parece cansado. O que está acontecendo?
>
> **P:** Doutor, [respira] estou com falta de ar [respira] há três dias. [respira] Piorou muito ontem à noite. [respira] Não consigo subir [respira] nem um lance de escada.
>
> **M:** Tem tosse? Dor no peito?
>
> **P:** Tosse seca, [respira] bastante. [respira] Dor no peito não, [respira] mas sinto um aperto [respira] quando respiro fundo. [respira] E tive febre ontem, [respira] trinta e oito e meio.
>
> **M:** O senhor usa algum remédio?
>
> **P:** Uso losartana [respira] cinquenta miligramas [respira] para pressão. [respira] E o médico tinha passado [respira] salbutamol, [respira] mas não está adiantando.
>
> **M:** Vou medir sua saturação agora. Pode ser necessário fazer um raio-x do tórax.
>
> **P:** Estou com medo, doutor. [respira] Nunca fiquei assim.

**Gabarito:**
- Sintomas: dispneia (3 dias, piora noturna), tosse seca, aperto torácico à inspiração profunda, febre 38,5 °C.
- Medicamentos: losartana 50 mg; salbutamol (sem dose).
- Sentimento esperado: **negativo** (medo).
- Medidas acústicas esperadas (versão `dispneia` × `_normal`): **mais pausas, menor taxa de fala, frases mais curtas**.
- Alerta esperado: **sim**. Termo crítico "falta de ar" + piora + febre, e sinais vocais de dificuldade respiratória.

---

## Consulta 3 — Fadiga em tratamento oncológico · `consulta_03_fadiga` e `consulta_03_fadiga_normal`

**Voz da paciente (versão `fadiga`):** cansada e arrastada. Fale **devagar**, com pouca variação de tom (voz "monótona"), volume baixo, e alongue o fim das palavras.
**Versão `_normal`:** o mesmo texto, com voz normal.

> **M:** Olá, como a senhora tem se sentido desde o último ciclo da quimioterapia?
>
> **P:** Muito cansada, doutora. Um cansaço que não passa nem dormindo. Faz uns dez dias que mal consigo sair da cama.
>
> **M:** Está conseguindo se alimentar?
>
> **P:** Pouco. Tenho enjoo quase todo dia. Estou tomando ondansetrona oito miligramas quando o enjoo vem, mas ajuda pouco. Acho que perdi uns três quilos.
>
> **M:** E o trastuzumabe, a senhora fez a aplicação na data certa?
>
> **P:** Fiz, sim. Mas ando com o coração meio acelerado, principalmente à noite. E as pernas estão um pouco inchadas.
>
> **M:** Isso é importante. Vamos antecipar o seu ecocardiograma.
>
> **P:** Está bem. Só queria voltar a ter um pouco de energia.

**Gabarito:**
- Sintomas: fadiga intensa (10 dias), náusea, perda de peso (3 kg), palpitações noturnas, edema de membros inferiores.
- Medicamentos: ondansetrona 8 mg (se necessário); trastuzumabe.
- Exame citado: ecocardiograma.
- Sentimento esperado: **negativo**.
- Medidas acústicas esperadas (`fadiga` × `_normal`): **menor taxa de fala, menor variação de F0 (voz monótona), menor intensidade**.
- Alerta esperado: **sim**. Palpitações + edema **em uso de trastuzumabe** sugerem possível cardiotoxicidade, a mesma regra clínica da Fase 3 (paciente P008, HER2+).

---

## Consulta 4 — Dor torácica com ansiedade · `consulta_04_dor_toracica`

**Voz do paciente:** ansiosa e **rápida**, um pouco atropelada, com tom mais agudo.

> **M:** O que o senhor está sentindo?
>
> **P:** Doutor, começou uma dor forte no peito faz uns quarenta minutos, uma pressão, como se tivesse um peso em cima. E está indo para o braço esquerdo e para o queixo.
>
> **M:** Está suando? Falta de ar?
>
> **P:** Estou suando frio, e um pouco de falta de ar, sim. Também senti enjoo. Eu tenho diabetes, uso metformina oitocentos e cinquenta miligramas duas vezes ao dia, e tomo AAS cem miligramas.
>
> **M:** Vamos fazer um eletrocardiograma agora mesmo.
>
> **P:** Doutor, é infarto? Meu pai morreu de infarto. Eu estou muito nervoso.

**Gabarito:**
- Sintomas: dor torácica em pressão (40 min), irradiação para o braço esquerdo e a mandíbula, sudorese fria, dispneia, náusea.
- Antecedentes: diabetes; história familiar de infarto.
- Medicamentos: metformina 850 mg 2× ao dia; AAS 100 mg.
- Exame: eletrocardiograma.
- Sentimento esperado: **muito negativo** (medo e ansiedade).
- Medidas acústicas esperadas: **taxa de fala alta, F0 mais alta**.
- Alerta esperado: **sim, urgente**. Termos críticos de síndrome coronariana aguda.

---

## Checklist de entrega

- [ ] `consulta_01_controle`
- [ ] `consulta_02_dispneia`
- [ ] `consulta_02_dispneia_normal`
- [ ] `consulta_03_fadiga`
- [ ] `consulta_03_fadiga_normal`
- [ ] `consulta_04_dor_toracica`

Salve os arquivos em `fase-04/data/raw/consultas/`, que fica fora do git (é a sua voz).
