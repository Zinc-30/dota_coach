#!/usr/bin/env python3
"""
S01 Main Execution Script - OpenDota Data Normalization Pipeline

This script orchestrates the complete pipeline:
1. Fetch OpenDota data (or use cache)
2. Standardize hero/ability entities
3. Deduplicate entities
4. Validate data quality
5. Export results to JSON files

Usage:
    python scripts/s01_prepare_entity_data.py [--fetch-fresh] [--output-dir data/processed]
"""

import sys
import os
import json
import argparse
from pathlib import Path
from typing import Dict, Any

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.data_pipeline.opendota_fetcher import OpenDotaFetcher
from src.data_pipeline.entity_standardizer import EntityStandardizer
from src.data_pipeline.validator import EntityValidator, DeduplicationEngine
from src.data_pipeline.schema import StandardizedEntity


def get_data_dirs():
    """Get data directory paths"""
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    raw_dir = os.path.join(project_root, 'data', 'raw')
    processed_dir = os.path.join(project_root, 'data', 'processed')
    return raw_dir, processed_dir


def fetch_opendota_data(raw_dir: str, fetch_fresh: bool = False) -> tuple:
    """Fetch and cache OpenDota data"""
    print("[1/5] Fetching OpenDota data...")
    
    fetcher = OpenDotaFetcher(cache_dir=raw_dir)
    
    try:
        heroes = fetcher.fetch_heroes(use_cache=not fetch_fresh)
        abilities = fetcher.fetch_abilities(use_cache=not fetch_fresh)
        
        print(f"  ✓ Fetched {len(heroes)} heroes")
        print(f"  ✓ Fetched {len(abilities)} abilities")
        
        return heroes, abilities
    except Exception as e:
        print(f"  ✗ Failed to fetch data: {e}")
        raise


def standardize_entities(heroes: Dict, abilities: Dict) -> list:
    """Standardize raw data to entities"""
    print("[2/5] Standardizing entities...")
    
    standardizer = EntityStandardizer(patch_version="7.36")
    entities = standardizer.standardize_all(heroes, abilities)
    
    print(f"  ✓ Created {len(entities)} standardized entities")
    print(f"    - Heroes: {standardizer.validation_result.heroes_count}")
    print(f"    - Abilities: {standardizer.validation_result.abilities_count}")
    
    return entities


def deduplicate_entities(entities: list) -> tuple:
    """Remove duplicate entity_ids"""
    print("[3/5] Deduplicating entities...")
    
    dedup_entities, report = DeduplicationEngine.deduplicate(entities)
    
    print(f"  ✓ Original count: {report['original_count']}")
    print(f"  ✓ After dedup: {report['deduplicated_count']}")
    print(f"  ✓ Removed: {report['removed_count']}")
    
    return dedup_entities, report


def validate_entities(entities: list) -> Dict[str, Any]:
    """Validate entity data quality"""
    print("[4/5] Validating entity data...")
    
    validator = EntityValidator()
    result = validator.validate_all(entities)
    report = validator.get_report()
    
    print(f"  ✓ Total entities: {report['summary']['total_entities']}")
    print(f"  ✓ Duplicate IDs: {report['issues']['duplicate_ids_count']}")
    print(f"  ✓ Missing fields: {report['issues']['missing_fields_count']}")
    print(f"  ✓ Missing Chinese names: {report['issues']['missing_chinese_names_count']}")
    print(f"  ✓ Status: {report['summary']['status']}")
    
    return report


def export_results(entities: list, report: Dict, processed_dir: str) -> None:
    """Export standardized data to JSON files"""
    print("[5/5] Exporting results...")
    
    Path(processed_dir).mkdir(parents=True, exist_ok=True)
    
    # Export all entities
    entities_file = os.path.join(processed_dir, 'standardized_entities.json')
    with open(entities_file, 'w', encoding='utf-8') as f:
        entity_dicts = [e.to_dict() for e in entities]
        json.dump(entity_dicts, f, ensure_ascii=False, indent=2)
    print(f"  ✓ Exported {len(entities)} entities to {entities_file}")
    
    # Export validation report
    report_file = os.path.join(processed_dir, 'validation_report.json')
    with open(report_file, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(f"  ✓ Exported validation report to {report_file}")
    
    # Export Chinese aliases sample (at least 20)
    chinese_samples = []
    for entity in entities:
        if entity.canonical_name_zh and '待补充' not in entity.canonical_name_zh:
            sample = {
                'entity_id': entity.entity_id,
                'type': entity.entity_type.value,
                'english': entity.canonical_name_en,
                'chinese': entity.canonical_name_zh,
                'aliases_sample': entity.aliases[:5],
                'search_tokens_sample': entity.search_tokens[:5]
            }
            chinese_samples.append(sample)
            if len(chinese_samples) >= 20:
                break
    
    if len(chinese_samples) < 20:
        print(f"  ⚠ Warning: Only {len(chinese_samples)} entities with Chinese names available")
    
    samples_file = os.path.join(processed_dir, 'chinese_aliases_sample.json')
    with open(samples_file, 'w', encoding='utf-8') as f:
        json.dump(chinese_samples, f, ensure_ascii=False, indent=2)
    print(f"  ✓ Exported {len(chinese_samples)} Chinese alias samples to {samples_file}")


def main():
    parser = argparse.ArgumentParser(
        description='S01 Pipeline: OpenDota Data Normalization'
    )
    parser.add_argument(
        '--fetch-fresh',
        action='store_true',
        help='Fetch fresh data from OpenDota API instead of using cache'
    )
    parser.add_argument(
        '--output-dir',
        default=None,
        help='Output directory for processed data'
    )
    
    args = parser.parse_args()
    
    raw_dir, processed_dir = get_data_dirs()
    if args.output_dir:
        processed_dir = args.output_dir
    
    print("=" * 60)
    print("S01: OpenDota Data Normalization Pipeline")
    print("=" * 60)
    
    try:
        # Execute pipeline
        heroes, abilities = fetch_opendota_data(raw_dir, args.fetch_fresh)
        entities = standardize_entities(heroes, abilities)
        dedup_entities, dedup_report = deduplicate_entities(entities)
        validation_report = validate_entities(dedup_entities)
        export_results(dedup_entities, validation_report, processed_dir)
        
        print("=" * 60)
        print("✓ Pipeline completed successfully")
        print("=" * 60)
        
        return 0
    
    except Exception as e:
        print("=" * 60)
        print(f"✗ Pipeline failed: {e}")
        print("=" * 60)
        import traceback
        traceback.print_exc()
        return 1


if __name__ == '__main__':
    sys.exit(main())
