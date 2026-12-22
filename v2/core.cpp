#include "ranking/BM25.h"
#include "ranking/TFIDF.h"
#include <set>
using namespace minisearch;

namespace {
TextProcessor processor;
InvertedIndex idx;
double lengthSum = 0;
}

// Build once before accepting queries. IDs are row offsets in the Python corpus.
extern "C" void add(int id, const char* title, const char* body) {
    Document doc;
    doc.title = title;
    doc.content = body;
    idx.indexDocument(id, processor.analyze(doc));
    lengthSum += weightedDocumentLength(*idx.findDocument(id), {});
}

extern "C" void scores(const char* query, int tfidf, double* result) {
    BM25Ranker bm;
    TFIDFRanker tf;
    const Ranker& ranker = tfidf ? static_cast<const Ranker&>(tf) : bm;
    CollectionStats stats{idx.documentCount(), lengthSum / idx.documentCount()};
    auto terms = processor.tokenizeQuery(query);
    // Union candidates so natural-language queries can match partial evidence.
    for (const auto& term : std::set<std::string>(terms.begin(), terms.end())) {
        const auto* list = idx.findTerm(term);
        if (!list) continue;
        for (const auto& p : list->postings)
            result[p.doc] += ranker.scoreTerm(term, *list, p, *idx.findDocument(p.doc), stats);
    }
}
