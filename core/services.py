from decimal import Decimal
from django.db import transaction
from .models import Result, Exam, Inscription


def apply_cutoff_with_ties(exam_id, target_cutoff_count):
    """
    Applies smart cutoff logic for a given exam.

    If target_cutoff_count is 10, but the 9th, 10th, and 11th candidates
    have the exact same score, the system automatically extends the cutoff
    so all 11 candidates qualify (is_qualified = True).

    Any candidates below the extended cutoff score will have is_qualified = False.
    """
    try:
        exam = Exam.objects.get(pk=exam_id)
    except Exam.DoesNotExist:
        return {'success': False, 'error': f'Exam with id {exam_id} does not exist.'}

    results = list(Result.objects.filter(exam=exam).order_by('-score', 'id'))

    if not results:
        return {'success': True, 'qualified_count': 0, 'cutoff_score': None, 'message': 'No results found for this exam.'}

    total_results = len(results)

    # If requested count is greater than or equal to total candidates, all qualify
    if target_cutoff_count >= total_results:
        with transaction.atomic():
            Result.objects.filter(exam=exam).update(is_qualified=True)
        return {
            'success': True,
            'qualified_count': total_results,
            'cutoff_score': float(results[-1].score),
            'message': f'All {total_results} participants qualified (cutoff count {target_cutoff_count} >= total {total_results}).'
        }

    # Identify the score at the target cutoff threshold (0-indexed: target_cutoff_count - 1)
    cutoff_threshold_index = target_cutoff_count - 1
    cutoff_score = results[cutoff_threshold_index].score

    # Extend cutoff to include all participants whose score is >= cutoff_score
    qualified_results = [r for r in results if r.score >= cutoff_score]
    disqualified_results = [r for r in results if r.score < cutoff_score]

    qualified_ids = [r.id for r in qualified_results]
    disqualified_ids = [r.id for r in disqualified_results]

    with transaction.atomic():
        Result.objects.filter(id__in=qualified_ids).update(is_qualified=True)
        Result.objects.filter(id__in=disqualified_ids).update(is_qualified=False)

    return {
        'success': True,
        'qualified_count': len(qualified_results),
        'cutoff_score': float(cutoff_score),
        'target_cutoff_count': target_cutoff_count,
        'extended': len(qualified_results) > target_cutoff_count,
        'message': f"Cutoff applied successfully. {len(qualified_results)} participants qualified with score >= {cutoff_score}."
    }
