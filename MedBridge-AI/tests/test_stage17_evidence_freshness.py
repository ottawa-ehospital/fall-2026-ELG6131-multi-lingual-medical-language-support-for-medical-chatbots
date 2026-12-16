"""Stage 17 offline regressions; no API key, networking, or PDF indexing."""
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from backend.chatbot import cited_passages, every_medical_bullet_cited, format_sourced_answer, get_reply, NO_EVIDENCE_MESSAGES, build_instructions
from backend.language_quality import arabic_reply_contains_spanish
from rag_service.engine import filter_relevant_passages
from rag_service.source_policy import is_retired, active_source_where, CURRENT_BP_PDF
from tools.stage17_preflight import inspect_index
from tools.stage17_quality_review import review_row

PASSAGES = [
    {'id':'S1','source': CURRENT_BP_PDF,'page':1,'text':'Stage 1 is 130–139 or 80–89 mmHg.'},
    {'id':'S2','source':CURRENT_BP_PDF,'page':1,'text':'Stage 2 starts at 140 or 90 mmHg.'},
]

class Stage17QualityTests(unittest.TestCase):
    def test_2025_chart_context_is_attributed_not_universal(self):
        instructions = build_instructions('English',None,PASSAGES,include_evidence=False)
        self.assertIn('US adult classification',instructions)
        self.assertIn('isolated reading',instructions)

    def test_old_bp_document_is_retired(self):
        self.assertTrue(is_retired('WES09-DASH-HBP.pdf'))
        self.assertFalse(is_retired(CURRENT_BP_PDF))
        self.assertEqual(active_source_where(), {'source': {'$ne': 'WES09-DASH-HBP.pdf'}})

    def test_filter_excludes_retired_even_if_similarity_is_high(self):
        result = filter_relevant_passages(
            query_embedding=[1.0, 0.0], ids=['old','new'],
            documents=['Old threshold','2025 classification'],
            metadatas=[{'source':'WES09-DASH-HBP.pdf','page':1},
                       {'source':CURRENT_BP_PDF,'page':1}],
            stored_embeddings={'old':[1.0,0.0], 'new':[0.99,0.1]},
            threshold=0.42,
        )
        self.assertEqual([x['source'] for x in result], [CURRENT_BP_PDF])

    def test_combined_valid_citations_are_parsed(self):
        refs=cited_passages('Supported claim [S1,S2]',PASSAGES)
        self.assertEqual([p['id'] for p in refs], ['S1','S2'])
        refs2=cited_passages('Supported claim [S1, S2] [S1]',PASSAGES)
        self.assertEqual([p['id'] for p in refs2],['S1','S2'])

    def test_invented_or_broken_citation_fails_closed(self):
        for answer in ('Claim [S1,S99]', 'Claim [S1,foo]', 'Claim [S1, S3]'):
            self.assertEqual(format_sourced_answer(answer,PASSAGES,'English'),NO_EVIDENCE_MESSAGES['English'])

    def test_each_medical_bullet_must_have_marker(self):
        self.assertTrue(every_medical_bullet_cited('- BP: elevated [S1]\n- Stage 2 [S2]'))
        self.assertFalse(every_medical_bullet_cited('- BP: elevated [S1]\n- Stage 2'))
        self.assertEqual(format_sourced_answer('- BP: elevated [S1]\n- Stage 2',PASSAGES,'English'),NO_EVIDENCE_MESSAGES['English'])

    def test_latin_medical_units_are_not_flagged_in_arabic(self):
        self.assertFalse(arabic_reply_contains_spanish('الضغط 130/80 mmHg، ودواء 5 mg.'))

    def test_observed_gulf_spanish_word_is_flagged(self):
        self.assertTrue(arabic_reply_contains_spanish('نع considera الضغط مرتفع.'))
        self.assertFalse(arabic_reply_contains_spanish('ماذا تعني considera؟', 'ماذا تعني considera؟'))

    def test_preflight_checks_pdf_presence_and_index_without_network(self):
        with tempfile.TemporaryDirectory() as temp:
            base=Path(temp)
            fake=SimpleNamespace(get=lambda include: {'metadatas':[{'source':CURRENT_BP_PDF}]})
            self.assertFalse(inspect_index(base, fake)[0])
            docs=base/'rag_service'/'documents'; docs.mkdir(parents=True)
            (docs/CURRENT_BP_PDF).write_bytes(b'%PDF-example')
            self.assertTrue(inspect_index(base,fake)[0])

    def test_audit_can_flag_old_baseline(self):
        row={'id':'BP-AR-GULF','language':'Arabic (العربية)','question':'وش يعني ضغط الدم؟',
             'observed_behavior':'sourced','response':'نع considera الضغط مرتفع [S1]\nSources: WES09-DASH-HBP.pdf'}
        self.assertIn('retired_source_cited',review_row(row))
        self.assertIn('unexpected_spanish_in_arabic',review_row(row))

    @patch('backend.ai_client.create_client')
    @patch('rag_service.engine.retrieve',return_value=PASSAGES)
    @patch('backend.chatbot.classify_evidence',return_value='SUPPORTED')
    def test_gulf_leak_retries_once_then_succeeds(self,gate,retrieve,create):
        outputs=iter(['ارتفاع الضغط considera [S1]', 'ارتفاع ضغط الدم يعني ضغط مرتفع [S1]'])
        create.return_value.responses.create.side_effect=lambda **kw: SimpleNamespace(output_text=next(outputs))
        result=get_reply('وش يعني ارتفاع ضغط الدم؟',language='Arabic (العربية)',arabic_variety='Gulf Arabic (الخليجية)')
        self.assertIn('ارتفاع ضغط الدم',result)
        self.assertNotIn('considera',result)
        self.assertEqual(create.return_value.responses.create.call_count,2)

    @patch('backend.ai_client.create_client')
    @patch('rag_service.engine.retrieve',return_value=PASSAGES)
    @patch('backend.chatbot.classify_evidence',return_value='SUPPORTED')
    def test_gulf_leak_twice_fails_closed(self,gate,retrieve,create):
        create.return_value.responses.create.return_value=SimpleNamespace(output_text='considera الضغط مرتفع [S1]')
        result=get_reply('وش يعني ارتفاع ضغط الدم؟', language='Arabic (العربية)', arabic_variety='Gulf Arabic (الخليجية)')
        self.assertEqual(result, NO_EVIDENCE_MESSAGES['Arabic'])
        self.assertEqual(create.return_value.responses.create.call_count,2)

if __name__ == '__main__':
    unittest.main()
