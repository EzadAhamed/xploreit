document.addEventListener('DOMContentLoaded', function () {
    const courseSelect = document.getElementById('course_id');
    const startDateInput = document.getElementById('start_date');
    const slotTypeSelect = document.getElementById('slot_type');
    const endDateInput = document.getElementById('end_date');
    const endDateBadge = document.getElementById('calculated_end_date_badge');
    const projectDateBadge = document.getElementById('calculated_project_date_badge');

    const trainerSelect = document.getElementById('trainer_id');
    const batchForm = document.getElementById('batchForm');
    const studentListContainer = document.getElementById('student_list_container');
    const studentEnrollmentSection = document.getElementById('student_enrollment_section');
    const studentCountHint = document.getElementById('student_count_hint');
    const maxCapacityInput = document.getElementById('max_capacity');

    let initialTrainerId = '';
    let initialStudentIds = [];

    if (batchForm) {
        initialTrainerId = batchForm.getAttribute('data-initial-trainer') || '';
        try {
            initialStudentIds = JSON.parse(batchForm.getAttribute('data-initial-students') || '[]');
        } catch (e) {
            console.error('Error parsing initial students:', e);
        }
    }

    function suggestStartDate() {
        if (!courseSelect || !startDateInput) return;
        const courseId = courseSelect.value;
        if (!courseId) return;

        const batchId = batchForm ? (batchForm.getAttribute('data-batch-id') || '') : '';
        if (batchId) {
            return; // Edit mode: do not suggest automatically
        }

        fetch(`/api/suggest-start-date?course_id=${encodeURIComponent(courseId)}`)
            .then(res => res.json())
            .then(data => {
                if (data.success && data.suggested_start_date) {
                    startDateInput.value = data.suggested_start_date;
                    calculateEstimatedEndDate();
                }
            })
            .catch(err => console.error('Error fetching suggested start date:', err));
    }

    function calculateEstimatedEndDate() {
        if (!courseSelect || !startDateInput || !slotTypeSelect || !endDateInput) return;

        const courseId = courseSelect.value;
        const startDate = startDateInput.value;
        const slotType = slotTypeSelect.value;

        if (courseId && startDate && slotType) {
            if (endDateBadge) {
                endDateBadge.innerText = 'Calculating...';
                endDateBadge.style.display = 'inline-block';
            }

            fetch(`/api/calculate-end-date?course_id=${encodeURIComponent(courseId)}&start_date=${encodeURIComponent(startDate)}&slot_type=${encodeURIComponent(slotType)}`)
                .then(response => response.json())
                .then(data => {
                    if (data.success && data.end_date) {
                        endDateInput.value = data.end_date;
                        if (endDateBadge) {
                            endDateBadge.innerText = `AI Calculated: ${data.end_date}`;
                            endDateBadge.className = 'badge badge-info';
                        }
                        updateTrainersAndStudents();
                    } else {
                        if (endDateBadge) {
                            endDateBadge.innerText = data.error || 'Calculation unavailable';
                            endDateBadge.className = 'badge badge-warning';
                        }
                    }
                })
                .catch(err => {
                    console.error('Error calculating end date:', err);
                    if (endDateBadge) {
                        endDateBadge.innerText = 'Calculation failed';
                        endDateBadge.className = 'badge badge-warning';
                    }
                });
        }
    }

    function updateTrainersAndStudents() {
        if (!courseSelect) return;
        const courseId = courseSelect.value;

        if (!courseId) {
            if (trainerSelect) {
                trainerSelect.innerHTML = '<option value="">-- Unassigned --</option>';
            }
            if (studentEnrollmentSection) {
                studentEnrollmentSection.style.display = 'none';
            }
            return;
        }

        const slotType = slotTypeSelect ? slotTypeSelect.value : '';
        const startDate = startDateInput ? startDateInput.value : '';
        const endDate = endDateInput ? endDateInput.value : '';
        const batchId = batchForm ? (batchForm.getAttribute('data-batch-id') || '') : '';

        // Build query params
        let queryParams = `?slot_type=${encodeURIComponent(slotType)}&start_date=${encodeURIComponent(startDate)}&end_date=${encodeURIComponent(endDate)}`;
        if (batchId) {
            queryParams += `&exclude_batch_id=${encodeURIComponent(batchId)}`;
        }

        // Fetch Trainers
        fetch(`/api/courses/${courseId}/trainers${queryParams}`)
            .then(res => res.json())
            .then(data => {
                if (data.success && trainerSelect) {
                    let html = '<option value="">-- Unassigned --</option>';
                    let warningHtml = '';
                    
                    data.trainers.forEach(t => {
                        const isSelected = (t.trainer_id.toString() === trainerSelect.value.toString() || t.trainer_id.toString() === initialTrainerId.toString());
                        const selectedAttr = isSelected ? 'selected' : '';
                        
                        if (!t.has_conflict) {
                            html += `<option value="${t.trainer_id}" ${selectedAttr}>${t.full_name} (Skills: ${t.skills})</option>`;
                        } else {
                            if (isSelected) {
                                html += `<option value="${t.trainer_id}" ${selectedAttr} disabled>${t.full_name} (Conflict: already booked in ${t.conflict_batch_name})</option>`;
                                warningHtml = `<div style="color: #ff4d4d; margin-top: 0.25rem; font-size: 0.85rem;">Trainer ${t.full_name} is already assigned to batch "${t.conflict_batch_name}" during that time.</div>`;
                            }
                        }
                    });
                    trainerSelect.innerHTML = html;
                    
                    let warningEl = document.getElementById('trainer_conflict_warning');
                    if (!warningEl) {
                        warningEl = document.createElement('div');
                        warningEl.id = 'trainer_conflict_warning';
                        trainerSelect.parentNode.appendChild(warningEl);
                    }
                    warningEl.innerHTML = warningHtml;
                }
            })
            .catch(err => console.error('Error fetching trainers:', err));

        // Fetch Students
        fetch(`/api/courses/${courseId}/students${queryParams}`)
            .then(res => res.json())
            .then(data => {
                if (data.success && studentListContainer && studentEnrollmentSection) {
                    if (data.students.length === 0) {
                        studentListContainer.innerHTML = '<div style="color: var(--text-muted); font-size: 0.9rem; padding: 0.5rem 0;">No active students enrolled in this course.</div>';
                    } else {
                        let html = '';
                        let availableCount = 0;
                        data.students.forEach(s => {
                            const isChecked = initialStudentIds.includes(s.student_id) ? 'checked' : '';
                            
                            if (!s.has_conflict) {
                                html += `
                                    <label class="student-checkbox-item">
                                        <input type="checkbox" name="student_ids" value="${s.student_id}" ${isChecked} class="student-checkbox">
                                        <div class="student-info">
                                            <span class="student-name">${s.full_name}</span>
                                            <span class="student-details">${s.email} | ${s.phone}</span>
                                        </div>
                                    </label>
                                `;
                                availableCount++;
                            }
                        });
                        
                        if (availableCount === 0) {
                            studentListContainer.innerHTML = '<div style="color: var(--text-muted); font-size: 0.9rem; padding: 0.5rem 0;">No active students available for this course slot.</div>';
                        } else {
                            studentListContainer.innerHTML = html;
                        }

                        const checkboxes = studentListContainer.querySelectorAll('.student-checkbox:not(.student-checkbox-disabled)');
                        checkboxes.forEach(cb => {
                            cb.addEventListener('change', validateCapacity);
                        });
                    }
                    studentEnrollmentSection.style.display = 'block';
                    validateCapacity();
                }
            })
            .catch(err => console.error('Error fetching students:', err));
    }

    function validateCapacity() {
        if (!studentListContainer || !maxCapacityInput) return;
        const selectedCount = studentListContainer.querySelectorAll('.student-checkbox:checked').length;
        const maxCapacity = parseInt(maxCapacityInput.value, 10) || 30;

        if (studentCountHint) {
            studentCountHint.innerText = `${selectedCount} / ${maxCapacity} student(s) selected`;
            if (selectedCount > maxCapacity) {
                studentCountHint.style.color = '#ff4d4d';
                studentCountHint.innerText += ' (Exceeds Max Capacity!)';
            } else {
                studentCountHint.style.color = '';
            }
        }
    }

    const recContainer = document.getElementById('ai-recommendation-container');
    const recContent = document.getElementById('ai-recommendation-content');
    let lastInteracted = 'course';

    function formatDateDisplay(dateStr) {
        if (!dateStr) return '';
        const parts = dateStr.split('-');
        if (parts.length === 3) {
            return `${parts[2]}-${parts[1]}-${parts[0]}`;
        }
        return dateStr;
    }

    function updateAIRecommendations() {
        if (!recContainer || !recContent) return;
        
        const courseId = courseSelect ? courseSelect.value : '';
        const trainerId = trainerSelect ? trainerSelect.value : '';
        
        if (!courseId && !trainerId) {
            recContainer.style.display = 'none';
            return;
        }
        
        let url = '/api/recommendations?';
        const isTrainerMode = (lastInteracted === 'trainer' && trainerId) || (!courseId && trainerId);
        
        if (isTrainerMode) {
            url += `trainer_id=${encodeURIComponent(trainerId)}`;
        } else if (courseId) {
            url += `course_id=${encodeURIComponent(courseId)}`;
        } else {
            recContainer.style.display = 'none';
            return;
        }
        
        const targetSpan = document.getElementById('ai-recommendation-target');
        if (targetSpan) {
            if (isTrainerMode && trainerSelect && trainerSelect.selectedIndex > -1) {
                targetSpan.innerText = `for trainer ${trainerSelect.options[trainerSelect.selectedIndex].text}`;
            } else if (!isTrainerMode && courseSelect && courseSelect.selectedIndex > -1) {
                targetSpan.innerText = `for ${courseSelect.options[courseSelect.selectedIndex].text} course`;
            } else {
                targetSpan.innerText = '';
            }
        }
        

        fetch(url)
            .then(res => res.json())
            .then(data => {
                if (data.success && data.recommendations && data.recommendations.length > 0) {
                    let html = '';
                    if (!isTrainerMode) {
                        // Course recommendations table
                        html = `
                            <table class="recs-table">
                                <thead>
                                    <tr>
                                        <th>Slot</th>
                                        <th>Earliest Start Date</th>
                                        <th>End Date</th>
                                        <th>Available Trainers</th>
                                    </tr>
                                </thead>
                                <tbody>
                        `;
                        data.recommendations.forEach(r => {
                            const dispStart = formatDateDisplay(r.start_date);
                            const dispEnd = formatDateDisplay(r.end_date);
                            
                            html += `
                                <tr class="recs-row" data-slot="${r.slot}" data-start="${r.start_date}" data-end="${r.end_date}">
                                    <td><strong>${r.slot}</strong></td>
                                    <td><strong>${dispStart}</strong></td>
                                    <td><strong>${dispEnd}</strong></td>
                                    <td>${r.trainers}</td>
                                </tr>
                            `;
                        });
                        html += '</tbody></table>';
                    } else {
                        // Trainer recommendations table
                        html = `
                            <table class="recs-table">
                                <thead>
                                    <tr>
                                        <th>Slot</th>
                                        <th>Earliest Start Date</th>
                                        <th>End Date</th>
                                        <th>Qualified Courses</th>
                                    </tr>
                                </thead>
                                <tbody>
                        `;
                        data.recommendations.forEach(r => {
                            const dispStart = formatDateDisplay(r.start_date);
                            
                            let coursesListHtml = '<ul class="recs-list">';
                            let endDatesHtml = '<ul class="recs-list" style="list-style-type: none; padding-left: 0;">';
                            r.courses.forEach(c => {
                                coursesListHtml += `<li class="rec-course-item" data-course-id="${c.course_id}" data-end-date="${c.end_date}" style="color: var(--primary); text-decoration: underline; cursor: pointer;"><strong>${c.course_name}</strong> (Click to select)</li>`;
                                endDatesHtml += `<li><strong>${formatDateDisplay(c.end_date)}</strong></li>`;
                            });
                            coursesListHtml += '</ul>';
                            endDatesHtml += '</ul>';
                            
                            html += `
                                <tr class="recs-row trainer-rec-row" data-slot="${r.slot}" data-start="${r.start_date}">
                                    <td><strong>${r.slot}</strong></td>
                                    <td><strong>${dispStart}</strong></td>
                                    <td>${endDatesHtml}</td>
                                    <td>${coursesListHtml}</td>
                                </tr>
                            `;
                        });
                        html += '</tbody></table>';
                    }
                    recContent.innerHTML = html;
                    recContainer.style.display = 'block';
                    
                    // Bind click handlers to table rows for Course selection
                    if (!isTrainerMode) {
                        const rows = recContent.querySelectorAll('.recs-row');
                        rows.forEach(row => {
                            row.addEventListener('click', function() {
                                const slot = this.getAttribute('data-slot');
                                const start = this.getAttribute('data-start');
                                const end = this.getAttribute('data-end');
                                
                                if (slotTypeSelect) slotTypeSelect.value = slot;
                                if (startDateInput) startDateInput.value = start;
                                if (endDateInput) endDateInput.value = end;
                                
                                if (endDateBadge) {
                                    endDateBadge.innerText = `AI Calculated: ${end}`;
                                    endDateBadge.className = 'badge badge-info';
                                    endDateBadge.style.display = 'inline-block';
                                }
                                updateTrainersAndStudents();
                            });
                        });
                    } else {
                        // Bind click handlers to specific course items in trainer recs
                        const courseItems = recContent.querySelectorAll('.rec-course-item');
                        courseItems.forEach(item => {
                            item.addEventListener('click', function(e) {
                                e.stopPropagation(); // prevent row click
                                const row = this.closest('.recs-row');
                                const slot = row.getAttribute('data-slot');
                                const start = row.getAttribute('data-start');
                                const cid = this.getAttribute('data-course-id');
                                const end = this.getAttribute('data-end-date');
                                
                                if (courseSelect) {
                                    courseSelect.value = cid;
                                    updateTrainersAndStudents();
                                }
                                if (slotTypeSelect) slotTypeSelect.value = slot;
                                if (startDateInput) startDateInput.value = start;
                                if (endDateInput) endDateInput.value = end;
                                if (endDateBadge) {
                                    endDateBadge.innerText = `AI Calculated: ${end}`;
                                    endDateBadge.className = 'badge badge-info';
                                    endDateBadge.style.display = 'inline-block';
                                }
                            });
                        });
                    }
                } else {
                    recContainer.style.display = 'none';
                }
            })
            .catch(err => {
                console.error('Error fetching recommendations:', err);
                recContainer.style.display = 'none';
            });
    }

    if (courseSelect) {
        courseSelect.addEventListener('change', function() {
            lastInteracted = 'course';
            suggestStartDate();
            calculateEstimatedEndDate();
            updateTrainersAndStudents();
            updateAIRecommendations();
        });
    }
    if (trainerSelect) {
        trainerSelect.addEventListener('change', function() {
            lastInteracted = 'trainer';
            updateAIRecommendations();
        });
    }
    if (startDateInput) {
        startDateInput.addEventListener('change', calculateEstimatedEndDate);
        startDateInput.addEventListener('change', updateTrainersAndStudents);
    }
    if (slotTypeSelect) {
        slotTypeSelect.addEventListener('change', calculateEstimatedEndDate);
        slotTypeSelect.addEventListener('change', updateTrainersAndStudents);
    }
    if (endDateInput) {
        endDateInput.addEventListener('change', updateTrainersAndStudents);
    }
    if (maxCapacityInput) {
        maxCapacityInput.addEventListener('input', validateCapacity);
    }

    if (batchForm) {
        batchForm.addEventListener('submit', function (e) {
            const trainerConflict = document.getElementById('trainer_conflict_warning');
            if (trainerConflict && trainerConflict.innerHTML.trim() !== '') {
                alert("Cannot save batch: Trainer has a schedule conflict.");
                e.preventDefault();
                return;
            }
            
            const selectedCount = studentListContainer ? studentListContainer.querySelectorAll('.student-checkbox:checked').length : 0;
            const maxCapacity = parseInt(maxCapacityInput.value, 10) || 30;
            if (selectedCount > maxCapacity) {
                alert("Cannot save batch: Selected student count exceeds max capacity.");
                e.preventDefault();
                return;
            }
            
            // Monday start date validation on submit
            if (startDateInput && startDateInput.value) {
                const dateObj = new Date(startDateInput.value);
                // getUTCDay() returns 0 for Sunday, 1 for Monday
                if (dateObj.getUTCDay() !== 1) {
                    alert("Cannot save batch: Start date must be a Monday.");
                    e.preventDefault();
                    return;
                }
            }
        });
    }

    // Initial calculation & list fetch if editing or pre-filled
    if (courseSelect && courseSelect.value) {
        updateTrainersAndStudents();
        const batchId = batchForm ? (batchForm.getAttribute('data-batch-id') || '') : '';
        if (!batchId && startDateInput && !startDateInput.value) {
            suggestStartDate();
        } else if (startDateInput && startDateInput.value && slotTypeSelect && slotTypeSelect.value && (!endDateInput || !endDateInput.value)) {
            calculateEstimatedEndDate();
        }
        updateAIRecommendations();
    } else if (trainerSelect && trainerSelect.value) {
        updateAIRecommendations();
    }
});

