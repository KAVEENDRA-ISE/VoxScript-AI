# English translation

Install backend/requirements.txt and start the app normally. Choose a saved note or finish recording. Check the words, then choose Translate to English. Copy or download the separate preview before leaving. Editing the transcript clears the preview. No database migration is needed.

POST /api/translate takes {"text":"कल मेरी meeting है।"} and returns an english string. The backend translates Hindi in Devanagari and Kannada in Kannada script, including sentences mixed with English. English-only sentences are preserved. Romanized Hindi and Kannada are not supported. Names, ambiguous words, speech errors and unusual character combinations can affect accuracy. The Kannada conversion uses aligned Unicode positions, so uncommon characters may not map correctly.

The first translation downloads about 215 MiB of model data from Hugging Face. Transcript text goes to the application's own backend. Translation runs locally on that server, using CPU. To run offline set VOX_TRANSLATOR to the local model directory after downloading the six files listed in backend/services/translation.py.

Model credit: AI4Bharat, Gala et al., IndicTrans2 (2023), distilled Indic-to-English 200M. CTranslate2 conversion: https://huggingface.co/manasdutta04/indictrans2-indic-en-dist-200M-ct2 . Weights are downloaded separately.
